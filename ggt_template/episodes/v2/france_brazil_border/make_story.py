#!/usr/bin/env python3
"""Build story_v2.json for `france_brazil_border` (GlobeFlip original).

The episode is about the fact that France's longest land border is not in
Europe: it is the 730 km line between French Guiana and Brazil's Amapá.

Geometry is measured, not drawn by hand:
  * border_geom.json — the France–Brazil boundary chained from the OSM
    boundary ways (mouth of the Oyapock 4.508 N 51.637 W → the Suriname
    tripoint 2.340 N 54.506 W), split at the point 303.2 km from the tripoint
    so the two legs match the official 427.2 km river / 303.2 km watershed split.
  * spain_geom.json — the France–Spain boundary from Natural Earth 10m
    boundary lines, both sides of Andorra stitched together.

Drawn spans are shorter than the official traced lengths (a polyline drops the
meanders), so every measure carries `text` + `basis` + `basis_note` and
MEASURE_BASIS reports the gap instead of the label arguing with the line.

Run:  python3 make_story.py            # writes story_v2.json beside this file
      python3 make_story.py --fit      # re-fit overlay windows to the measured
                                      # master_timeline (beat lengths from TTS)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEO = json.loads((HERE / "border_geom.json").read_text())
ES = json.loads((HERE / "spain_geom.json").read_text())

# authored beat length the overlay windows were designed against
PLAN = 4.45

BLUE = "#2E5AAC"
CREAM = "#EDE3C8"
GERMANY = "#C0705A"          # a copper of its own: cream France, ochre Spain,
                             # gold Belgium, pale blue Switzerland
SAND = "#D9A356"
GOLD = "#E8C25A"
GREEN = "#4E9B57"


def label(text, **kw):
    d = {"kind": "label", "text": text}
    d.update(kw)
    return d


def number(text, sub, **kw):
    d = {"kind": "number", "text": text, "sub": sub, "size_h": 0.052,
         "pos": [0.5, 0.17]}
    d.update(kw)
    return d


def measure(pts, text, note, a=0.35, b=4.0, **kw):
    d = {"kind": "measure", "pts": pts, "text": text, "basis": "official",
         "basis_note": note, "col": [255, 244, 220], "w": 0.0045, "a": a, "b": b}
    d.update(kw)
    return d


def beat(bid, role, say, caps, cam, overlays=None, plate=None, extra=None,
         arrive_lead=None):
    """`say` is authored with | between clauses; the voice gets one clean sentence.

    `arrive_lead` is when the beat's first camera key is reached, in seconds
    after the beat's first cue (default 0.95, `autodirect.pass_say_sync`).
    """
    parts = [p.strip() for p in say.split("|")]
    assert len(parts) == len(caps), (bid, len(parts), len(caps))
    b = {"id": bid, "role": role, "say": " ".join(parts),
         "clauses": [{"say": s, "cap": c} for s, c in zip(parts, caps)],
         "cam": {"moves": cam}}
    if arrive_lead is not None:
        b["cam"]["arrive_lead"] = arrive_lead
    if overlays:
        b["overlays"] = overlays
    if plate:
        b["plate"] = plate
    if extra:
        b.update(extra)
    return b


B_FULL = GEO["full"]
B_RIVER = GEO["river"]
B_HILL = GEO["hill"]
M = GEO["mouth"]
T = GEO["tripoint"]
J = GEO["junction"]

# The Atlantic crossing is drawn, not implied: a dashed long-haul line from
# Paris to Cayenne with the airliner riding it (the longest-flight pattern).
# 21-23 s used to be four seconds of empty ocean under a chip.
TRANSIT = [[2.35, 48.86], [0.2, 47.6], [-7.0, 45.2], [-18.0, 40.0],
           [-30.0, 32.0], [-41.0, 22.0], [-48.5, 11.0], [-52.31, 4.92]]

# One border, two courses. The 427 km leg is water (the Oyapock) and the
# 303 km leg is a watershed along the Tumuc-Humac: drawn as one white line they
# were the same 730 km line twice. Each leg now has its own colour and weight.
RIVER_COL = [96, 208, 255]
HILL_COL = [246, 198, 104]

beats = [
    beat("b01_hook", "hook",
         "France has eight land borders. |Which one is the longest? |Germany? Spain?",
         ["France has eight land borders", "Which one is the longest?", "Germany? Spain?"],
         [[0.0, 6.0, 46.0, 46.0], [2.4, 2.0, 47.0, 40.0]],
         overlays=[
             label("France", region="France", a=0.3, b=4.4),
             label("Germany", region="Germany", a=0.6, b=4.2, fs=0.8),
             label("Spain", region="Spain", a=1.5, b=6.0, fs=0.85),
             label("Belgium", region="Belgium", a=2.5, b=6.6, fs=0.7),
         ],
         plate={"state": "sat", "fills": [
             {"region": "France", "col": CREAM, "a": 0.25, "b": 6.6, "alpha": 0.42,
              "ease": 0.8, "why": "the country the hook names"},
             # The hook asks `Germany? Spain?`: a country the line names while the
             # map writes its name is lit, like every other country on the plate
             # (2026-11-19, user: 독일도 프랑스처럼 경계선·색상이 들어가야).
             {"region": "Germany", "col": GERMANY, "a": 0.35, "b": 4.4, "alpha": 0.40,
              "ease": 0.7, "why": "Germany, named in the hook's last line"}]}),

    beat("b02_spain", "setup",
         "Start in the south. |Spain, along the Pyrenees. |Six hundred and twenty-three kilometres.",
         ["Start in the south", "Spain, along the Pyrenees",
          "Six hundred and twenty-three kilometres"],
         [[1.2, -1.6, 44.2, 13.0], [2.6, -0.8, 43.1, 8.2], [4.0, -0.3, 43.0, 7.0]],
         overlays=[
             measure(ES, "623 km",
                     "France–Spain is 623 km traced along the Pyrenees (IGN/CIA figures); "
                     "this polyline is the boundary simplified, 577 km of drawn span"),
             number("623 km", "SPAIN", a=0.5, b=4.3),
             label("Spain", region="Spain", a=0.3, b=4.6),
             label("France", region="France", a=0.3, b=4.6),
         ],
         plate={"state": "sat", "fills": [
             {"region": "Spain", "col": SAND, "a": 0.3, "b": 4.8, "alpha": 0.42,
              "ease": 0.7, "why": "Spain, named in the line"},
             {"region": "France", "col": CREAM, "a": -0.8, "b": 4.8, "alpha": 0.36,
              "ease": 0.7, "why": "France stays lit while its border is measured"}]}),

    beat("b03_north", "setup",
         "Belgium is close behind, at six hundred and twenty, |and Switzerland and Germany come up short.",
         ["Belgium is close behind",
          "Switzerland and Germany come up short"],
         # arrive_lead: the Belgian coast is reached 0.45 s into the cut, not
         # 0.95 s — the beat used to open on 1.25 s of bare plate (EMPTY_FRAME)
         [[1.7, 4.6, 50.4, 6.6], [3.4, 8.4, 47.2, 6.2]],
         arrive_lead=0.45,
         overlays=[
             number("620 km", "BELGIUM", a=0.5, b=2.2, pos=[0.5, 0.18]),
             label("Belgium", region="Belgium", a=0.2, b=2.4),
             label("Switzerland", region="Switzerland", a=2.4, b=4.9, fs=0.75),
             label("Germany", region="Germany", a=2.6, b=4.9, fs=0.7),
         ],
         plate={"state": "sat", "fills": [
             {"region": "Belgium", "col": GOLD, "a": 0.3, "b": 2.4, "alpha": 0.42,
              "ease": 0.6, "why": "Belgium, the number this beat counts"},
             {"region": "Switzerland", "col": "#9BC0E0", "a": 2.3, "b": 5.0,
              "alpha": 0.38, "ease": 0.6, "why": "Switzerland, named in the line"}]}),

    beat("b04_turn", "turn",
         "None of them is the longest. |The winner is not in Europe at all.",
         ["None of them is the longest", "The winner is not in Europe"],
         [[2.2, -4.0, 42.0, 64.0]],
         overlays=[
             {"kind": "display", "text": "NOT IN EUROPE", "size_h": 0.04,
              "pos": [0.5, 0.18], "a": 1.0, "b": 4.4},
         ]),

    beat("b05_jump", "turn",
         "Cross the Atlantic, |the whole ocean, |to the north coast of South America.",
         ["Cross the Atlantic", "the whole ocean", "the north coast of South America"],
         [[1.9, -46.0, 15.0, 40.0, "cruise"]],
         overlays=[
             {"kind": "route", "pts": TRANSIT, "style": "barber", "col": [214, 48, 42],
              "dash": [10, 8], "w": 0.0026, "thin": True, "glow": 0, "reveal": 0.0,
              "rider": "airliner", "rider_h": 0.075, "ride": "cruise", "ride_speed": 0.07,
              "persist": "transit", "a": -0.15, "b": 4.3},
             {"kind": "prop", "icon": "airliner", "id": "transit-air", "path": TRANSIT,
              "span": [0.46, 0.94], "h": 0.066, "enter": "pop", "yaw_lock": 0, "rot": 135,
              "why": "the crossing is a flight from Paris to Cayenne",
              "a": -0.15, "b": 4.3},
             label("ATLANTIC OCEAN", pos=[0.31, 0.30], a=0.4, b=4.4, fs=0.8),
         ]),

    beat("b06_guiana", "turn",
         "This is French Guiana. |Same country, different continent.",
         ["This is French Guiana", "Same country, different continent"],
         [[0.06, -53.9, 3.9, 15.0, "cut"], [2.3, -53.4, 4.1, 11.0]],
         overlays=[
             label("French Guiana", region="France|Guyane française", a=0.3, b=4.6),
             {"kind": "capital", "text": "CAYENNE", "geo": [-52.3135, 4.9224],
              "a": 0.3, "b": 4.6},
             label("Brazil", region="Brazil", a=2.6, b=5.0, fs=0.8),
         ],
         plate={"state": "sat", "fills": [
             {"region": "France|Guyane française", "col": BLUE, "a": 0.1, "b": 5.0,
              "alpha": 0.46, "ease": 0.6,
              "why": "French Guiana, named in the line"},
             {"region": "Suriname", "col": "#6F7D5E", "a": 0.1, "b": 4.8,
              "alpha": 0.16, "ease": 0.6,
              "why": "the neighbour on the western side of the frame, kept neutral"}]}),

    beat("b07_river", "turn",
         "The border runs from the Atlantic |up the Oyapock river.",
         ["The border runs from the Atlantic", "up the Oyapock river"],
         [[2.0, -52.0, 3.9, 5.4]],
         overlays=[
             {"kind": "route", "id": "border", "pts": B_RIVER, "col": [255, 255, 255],
              "w": 0.007, "reveal": 3.0, "a": 0.3, "b": 4.8},
             label("OYAPOCK", pos=[0.3, 0.26], a=0.9, b=6.0, fs=0.8),
             label("ATLANTIC", pos=[0.74, 0.18], a=0.4, b=3.6, fs=0.7),
         ],
         plate={"state": "sat", "fills": [
             {"region": "France|Guyane française", "col": BLUE, "a": -0.9, "b": 5.0,
              "alpha": 0.34, "ease": 0.5, "why": "the French side of the border"}]}),

    beat("b08_730", "payoff",
         "Seven hundred and thirty kilometres. |France's longest border.",
         ["Seven hundred and thirty kilometres", "France's longest border"],
         [[2.3, -53.1, 3.4, 8.6]],
         overlays=[
             # 2026-11-19: no white route under the measure — both drew the same
             # polyline, so the border read as a white ribbon with a glow. The
             # measure *is* the line (one stroke, one colour: comp.MEASURE_*).
             measure(B_FULL[::-1], "730 km",
                     "the France–Brazil border is 730.4 km traced (303.2 km watershed + "
                     "427.2 km Oyapock); this polyline is the boundary simplified, 636 km "
                     "of drawn span"),
             number("730 km", "THE LONGEST BORDER", a=0.5, b=4.4),
             label("Brazil", region="Brazil", a=0.4, b=4.8, fs=0.8),
         ]),

    beat("b09_river", "turn",
         "Four hundred and twenty-seven kilometres |of this border is river.",
         ["Four hundred and twenty-seven kilometres", "of this border is river"],
         [[2.1, -51.85, 3.9, 4.6]],
         overlays=[
             {"kind": "route", "id": "hill", "pts": B_HILL, "col": [150, 156, 162],
              "w": 0.0040, "thin": True, "a": -1.0, "b": 4.4},
             # the river leg is drawn by its measure (RIVER_COL core), not twice
             measure(B_RIVER[::-1], "427 km",
                     "427.2 km of the border runs down the Oyapock; the drawn river leg is "
                     "389 km because the polyline drops its meanders", w=0.0055,
                     col=RIVER_COL),
             number("427 km", "THE RIVER", a=0.4, b=4.2),
         ]),

    beat("b10_hills", "turn",
         "The rest, three hundred and three, |runs along the watershed.",
         ["The rest, three hundred and three", "runs along the watershed"],
         [[2.2, -53.9, 2.35, 6.8]],
         overlays=[
             {"kind": "route", "id": "river", "pts": B_RIVER, "col": [120, 150, 160],
              "w": 0.0040, "thin": True, "a": -1.0, "b": 4.5},
             # the watershed leg is drawn by its measure (HILL_COL core), not twice
             measure(B_HILL[::-1], "303 km",
                     "303.2 km of the border follows the watershed line along the Tumuc-Humac; "
                     "the drawn leg is 247 km of simplified course", w=0.0055,
                     col=HILL_COL),
             number("303 km", "THE WATERSHED", a=0.4, b=4.3),
             label("TUMUC-HUMAC", pos=[0.5, 0.52], a=1.0, b=4.6, fs=0.7),
         ]),

    beat("b11_1900", "turn",
         "France once claimed more. |In nineteen hundred, |an arbiter in Switzerland |moved the line to the river.",
         ["France once claimed more", "In nineteen hundred",
          "an arbiter in Switzerland", "moved the line to the river"],
         [[1.2, -52.2, 3.0, 15.0], [3.2, -52.5, 3.2, 10.0]],
         overlays=[
             {"kind": "number", "text": "1900", "sub": "THE ARBITRATION",
              "size_h": 0.05, "pos": [0.5, 0.17], "a": 0.5, "b": 2.8},
             {"kind": "chip", "text": "CLAIMED BY FRANCE", "pos": [0.5, 0.315],
              "a": 0.6, "b": 2.5},
             label("AMAPÁ", region="Brazil|Amapá", a=0.8, b=4.8, fs=0.7),
         ],
         plate={"state": "sat", "fills": [
             {"region": "Brazil|Amapá", "col": BLUE, "a": 0.5, "b": 2.7, "alpha": 0.3,
              "ease": 0.9,
              "why": "the land between the Oyapock and the Araguari that France claimed "
                     "until the 1900 arbitration"},
             {"region": "France|Guyane française", "col": BLUE, "a": -0.6, "b": 4.8,
              "alpha": 0.3, "ease": 0.5, "why": "the French side stays lit"}]}),

    beat("b12_bridge", "turn",
         "Today one bridge crosses it. |Oiapoque on the Brazilian side, |Saint-Georges on the French.",
         ["Today one bridge crosses it", "Oiapoque on the Brazilian side",
          "Saint-Georges on the French"],
         [[1.6, -51.84, 3.90, 1.15], [3.1, -51.84, 3.895, 0.78]],
         overlays=[
             {"kind": "capital", "text": "OIAPOQUE", "geo": [-51.8350, 3.8425],
              "a": 0.5, "b": 4.8},
             {"kind": "capital", "text": "SAINT-GEORGES", "geo": [-51.8020, 3.8890],
              "a": 0.8, "b": 4.8},
             label("THE BRIDGE", geo=[-51.8245, 3.8563], a=1.1, b=4.3, fs=0.7),
         ]),

    beat("b13_france", "payoff",
         "But this is not a colony. |French Guiana is France.",
         ["But this is not a colony", "French Guiana is France"],
         [[2.0, -53.0, 4.2, 12.0]],
         overlays=[
             label("France", region="France|Guyane française", a=0.3, b=4.7),
             {"kind": "chip", "text": "DÉPARTEMENT SINCE 1946", "pos": [0.5, 0.28],
              "a": 1.3, "b": 4.6},
         ],
         plate={"state": "sat", "fills": [
             {"region": "France|Guyane française", "col": BLUE, "a": 0.3, "b": 4.9,
              "alpha": 0.5, "ease": 0.7,
              "why": "French Guiana, a French département since 1946"}]}),

    beat("b14_eu", "turn",
         "It uses the euro. |It votes in Europe. |And Europe's spaceport sits here.",
         ["It uses the euro", "It votes in Europe", "And Europe's spaceport sits here"],
         [[2.4, -52.72, 5.12, 3.4]],
         overlays=[
             {"kind": "chip", "text": "THE EURO", "pos": [0.5, 0.24], "a": 0.3, "b": 2.0},
             {"kind": "chip", "text": "EU CITIZENS", "pos": [0.5, 0.24], "a": 1.6, "b": 3.2},
             label("KOUROU", pos=[0.30, 0.40], a=2.2, b=4.7, fs=0.72),
             {"kind": "pin", "geo": [-52.7695, 5.1595], "a": 2.3, "b": 4.7},
         ]),

    beat("b15_paris", "turn",
         "Seven thousand kilometres from Paris, |five degrees north of the equator.",
         ["Seven thousand kilometres from Paris", "five degrees north of the equator"],
         [[1.1, -52.72, 5.15, 1.15], [2.6, -52.71, 5.155, 0.62]],
         overlays=[
             {"kind": "chip", "text": "7,080 km TO PARIS", "pos": [0.5, 0.22],
              "a": 0.4, "b": 4.4},
             label("KOUROU", pos=[0.30, 0.44], a=0.3, b=2.6, fs=0.66),
             {"kind": "pin", "geo": [-52.7695, 5.1595], "a": 0.3, "b": 4.5},
             {"kind": "chip", "text": "5° NORTH", "pos": [0.5, 0.33], "a": 2.2, "b": 4.4},
         ]),

    beat("b16_close", "payoff",
         "So the longest land border France has |is not with Germany or Spain, |it is with Brazil, |seven hundred and thirty kilometres.",
         ["The longest land border", "is not with Germany or Spain",
          "It is with Brazil", "Seven hundred and thirty kilometres"],
         [[1.3, -52.6, 3.6, 9.5], [3.7, -53.1, 3.4, 7.6]],
         overlays=[
             measure(B_FULL[::-1], "730 km",
                     "730.4 km traced; the drawn polyline spans 636 km"),
             number("730 km", "BRAZIL", a=0.5, b=4.8),
             label("Brazil", pos=[0.72, 0.44], a=0.3, b=5.0, fs=0.85),
         ],
         plate={"fills": [
             # the Brazilian side of the border, in the same blue Amapá wore at
             # 44 s — the closing cut talks about Brazil, so Brazil is lit
             {"region": "Brazil|Amapá", "col": "#2E5AAC", "a": 0.30, "b": 6.7,
              "alpha": 0.30, "ease": 0.6,
              "why": "the Brazilian territory the border runs into"}]}),
]

story = {
    "id": "france_brazil_border",
    "title": "France's longest land border is with Brazil",
    "format": "70s",
    "total_hint": 70.0,
    "cam_range": "authored",
    "autodirect": {"props": False, "cover": True, "gaps": True, "numbers": True,
                   "crowds": False},
    "subjects": ["France", "Brazil", "Spain", "Belgium", "Switzerland", "Germany"],
    "projection": {"xs": 1.0},
    "grade": {"land": [116, 118, 96], "sea": [26, 88, 110]},
    "cam_policy": {"long_hold_s": 6.0, "sub_gap_s": 3.0, "burst_max": 1.1,
                   "target_dv": 2.2},
    "ref_stats": {
        "duration": 70.0,
        "words": None,               # filled below
        "wpm": 176,
        "hard_cuts": 1,
        "zoom_range_x": 110,
        "moves_per_10s": 3.6,
        "wpm_windows": [[0.0, 176], [10.0, 176], [20.0, 176], [30.0, 176],
                        [40.0, 176], [50.0, 176], [60.0, 176]],
        "note": "original episode: the pace target is the channel's 180-200 wpm band, "
                "so WPM_BAND compares quantiles against this flat profile",
    },
    "audio_first": {"wpm_target": 186, "clause_max_s": 3.3,
                    "pause_s": [0.12, 0.22], "first_word_s": 0.08,
                    "mix": {"bed": None, "sfx": "entrance_only", "lufs": -14}},
    "country_labels": False,
    "basemap": {"plates": ["world_z4", "eu_wide", "eu_west_z8", "guiana_mid_z7",
                           "france_guiana_z8", "guiana_s2_z10", "oyapock_z12",
                           "kourou_z12"]},
    "beats": beats,
}


def count_words(s: str) -> int:
    return len([w for w in s.replace("-", " ").split() if any(c.isalnum() for c in w)])


story["ref_stats"]["words"] = sum(count_words(b["say"]) for b in beats)


def fit_to_timeline(story_doc: dict, tl: dict) -> dict:
    """Scale every overlay window inside its beat to the measured beat length.

    The windows are authored against PLAN seconds; the voice decides the real
    length. Scaling per beat keeps the sequence (and the number windows that
    must not share a frame) exactly as designed.
    """
    by_id = {b["id"]: b for b in tl["beats"]}
    for b in story_doc["beats"]:
        t = by_id.get(b["id"])
        if not t:
            continue
        dur = max(1.0, t["t1"] - t["t0"])
        k = dur / PLAN
        # the last overlay must end before the beat does
        first_label = True
        for ov in b.get("overlays") or []:
            if ov.get("a", 0) > 0:
                ov["a"] = round(ov["a"] * k, 2)
            if ov.get("b") is not None:
                ov["b"] = round(min(ov["b"] * k, dur - 0.12), 2)
            # the beat's own name holds for the whole beat: it is the device that
            # keeps the frame from being plate-and-caption only (EMPTY_FRAME) and
            # it stops a duplicate auto tag being written for the same country
            if ov.get("kind") == "label" and not ov.get("pos") and ov.get("region"):
                if first_label:
                    ov["a"] = 0.08
                    first_label = False
        for mv in b["cam"]["moves"]:
            if mv[0] > 0:
                mv[0] = round(min(mv[0] * k, dur - 0.15), 2)
        # region labels hold until the next name in the same beat takes over, and
        # the last one holds to the cut: a gap between two names is a hole the
        # no-empty pass fills with a second tag for a country already named
        names = sorted([o for o in (b.get("overlays") or [])
                        if o.get("kind") == "label" and o.get("region") and not o.get("pos")],
                       key=lambda o: float(o.get("a") or 0))
        for i, o in enumerate(names):
            nxt = names[i + 1] if i + 1 < len(names) else None
            end = round(dur - 0.1, 2)
            if nxt is not None:
                na = float(nxt.get("a") or 0)
                if na - float(o.get("a") or 0) > 1.45:
                    end = round(na, 2)
            o["b"] = max(float(o.get("b") or 0), min(end, dur - 0.1))
        if b.get("plate"):
            for f in b["plate"].get("fills") or []:
                if f.get("a", 0) > 0:
                    f["a"] = round(f["a"] * k, 2)
                if f.get("b") is not None and f["b"] > 0:
                    f["b"] = round(min(f["b"] * k, dur - 0.05), 2)
    return story_doc


if __name__ == "__main__":
    doc = json.loads(json.dumps(story))
    if "--fit" in sys.argv:
        tl_p = HERE / "out" / "master_timeline.json"
        if not tl_p.is_file():
            raise SystemExit("--fit needs out/master_timeline.json (run ggt.py narrate first)")
        doc = fit_to_timeline(doc, json.loads(tl_p.read_text()))
    (HERE / "story_v2.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    print(json.dumps({"beats": len(doc["beats"]),
                      "words": doc["ref_stats"]["words"],
                      "fit": "--fit" in sys.argv}, ensure_ascii=False))
