"""Write the Louisiana and Greenland remake stories and silent timelines.

Measured from the Louisiana contact sheet (2.5 s cells, BmNSUb8HxCA) and the
Greenland public thumbnail plus auto-thumbs (oTTBp0g4eXw). Narration is our
own; yt-dlp was blocked, so the clock is stagecraft.silent_timeline.

    python3 episodes/v2/build_remakes.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "v2core"))
sys.path.insert(0, str(ROOT))

import stagecraft  # noqa: E402

EP = Path(__file__).resolve().parent

# 1803 republic, east of the Mississippi, Florida left to Spain.
EAST = [[
    [-81.6, 30.8], [-80.6, 32.2], [-79.2, 33.4], [-77.8, 34.4],
    [-75.6, 35.6], [-75.4, 37.6], [-74.8, 39.2], [-73.6, 40.8],
    [-70.8, 42.2], [-69.8, 43.8], [-67.0, 45.2], [-67.6, 47.3],
    [-70.2, 47.2], [-72.4, 45.0], [-75.2, 44.2], [-78.4, 43.6],
    [-82.2, 45.6], [-84.8, 46.5], [-89.2, 48.0], [-90.2, 46.8],
    [-89.6, 43.2], [-91.0, 40.2], [-90.1, 37.6], [-89.3, 35.2],
    [-89.1, 32.6], [-88.3, 30.4], [-85.4, 30.2], [-83.2, 30.4],
    [-81.6, 30.8],
]]
# Louisiana Purchase, simplified: mouth of the Mississippi to the Rockies.
LA = [[
    [-89.4, 29.1], [-89.2, 31.2], [-90.6, 33.4], [-91.3, 35.4],
    [-90.1, 38.2], [-89.8, 42.4], [-89.4, 47.2], [-97.0, 49.0],
    [-106.0, 49.0], [-114.0, 49.0], [-111.5, 42.5], [-108.5, 37.2],
    [-105.5, 32.2], [-102.8, 29.2], [-97.2, 25.9], [-93.6, 29.2],
    [-91.0, 29.0], [-89.4, 29.1],
]]
FL = [[
    [-87.5, 30.4], [-84.6, 29.8], [-82.6, 29.0], [-82.2, 27.2],
    [-81.6, 25.8], [-80.2, 25.2], [-80.1, 27.4], [-81.2, 29.4],
    [-81.6, 30.8], [-84.0, 30.5], [-87.5, 30.4],
]]
# A small target east of Paris so the symbolic territory cutout has somewhere to sit.
BESIDE = [[[7.2, 46.2], [10.4, 46.2], [8.8, 48.6]]]

COAST = [[-75.2, 36.6], [-73.2, 37.4], [-70.8, 38.6]]
ENVOY = [[-70.8, 38.6], [-60.0, 40.2], [-46.0, 43.2], [-30.0, 46.0],
         [-16.0, 47.2], [-7.5, 46.0], [-4.6, 45.0]]
FLEET = [[-5.2, 45.6], [-10.5, 43.6], [-16.5, 40.2], [-24.0, 35.5]]
GULF = [[-87.2, 26.6], [-88.4, 27.4], [-89.2, 28.3]]
RIVER = [[-90.18, 38.63], [-90.1, 36.4], [-90.5, 34.2], [-91.15, 32.4],
         [-90.85, 30.5], [-90.07, 29.95]]
# Copenhagen to the Davis Strait, ending offshore of Nuuk so the hull stays wet.
ICE = [[12.5, 55.7], [2.0, 58.0], [-12.0, 60.5], [-28.0, 62.5], [-42.0, 63.2],
       [-52.5, 63.6]]


def claus(say, cap):
    return {"say": say, "cap": cap}


def ov(**k):
    k.setdefault("a", 0.15)
    return k


def fill(region, col, a, b, why, **extra):
    d = {"region": region, "col": col, "a": a, "b": b, "alpha": 0.62, "why": why}
    d.update(extra)
    return d


def beat(i, role, say, clauses, moves, state, fills, overlays):
    return {
        "id": i, "role": role, "say": say, "clauses": clauses,
        "cam": {"moves": moves},
        "plate": {"state": state, "fills": fills},
        "overlays": overlays,
    }


def glide(t, lon, lat, hd):
    return [t, lon, lat, hd, "glide"]


def cut(lon, lat, hd):
    return [0.08, lon, lat, hd, "cut"]


POLICY = {
    "long_hold_s": 8.0, "sub_gap_s": 4.5, "sub_max": 1,
    "burst_max": 1.2, "burst_min": 0.4, "target_dv": 2.2, "target_zj": 1.0,
    "size": True,
}
GRADE = {"land": [188, 164, 114], "sea": [72, 142, 150]}


def louisiana():
    us = "#3EC8D8"
    fr = "#2E5FD6"
    br = "#D23C3C"
    sp = "#E08A32"
    nap = "portraits/napoleon_david_tuileries.jpg"
    jef = "portraits/jefferson_peale_1800.jpg"
    crop_n = [0.33, 0.0, 0.34, 0.20]
    crop_j = [0.08, 0.0, 0.84, 0.70]
    beats = [
        beat("b01_envoys", "hook",
             "Jefferson sent two envoys out across the Atlantic.",
             [claus("Jefferson sent two envoys", "two envoys sail"),
              claus("out across the Atlantic.", "across the Atlantic")],
             [glide(0.05, -79.5, 36.5, 26), glide(1.45, -74.0, 38.2, 22)],
             "sat",
             [fill(EAST, us, 0.15, 8.4, "the republic they sailed from", name="United States 1803", ease=0.7)],
             [ov(kind="label", text="USA", geo=[-80.2, 37.5], a=0.35, b=3.2),
              ov(kind="medallion", src=jef, name="JEFFERSON", size=0.22, crop=crop_j,
                 pos=[0.28, 0.42], a=0.4, b=2.7),
              ov(kind="prop", icon="warship", h=0.15, pid="envoy", sea=True, enter="rise",
                 geo=COAST[0], ride={"pts": COAST, "dur": 2.8}, a=0.35, b=3.4)]),
        beat("b02_crossing", "setup",
             "The ship kept west-to-east, and the coast fell behind.",
             [claus("The ship kept west to east,", "the ship keeps on"),
              claus("and the coast fell behind.", "the coast falls behind")],
             [glide(0.35, -60.0, 40.2, 18), glide(2.1, -30.0, 45.5, 20), glide(3.6, -10.0, 46.0, 16)],
             "sat", [],
             [ov(kind="prop", icon="warship", h=0.15, pid="envoy", sea=True, enter="hold",
                 geo=ENVOY[0], ride={"pts": ENVOY, "dur": 4.0}, a=0.05, b=4.5)]),
        beat("b03_paris", "setup",
             "They came ashore to bargain with Napoleon.",
             [claus("They came ashore to bargain", "ashore to bargain"),
              claus("with Napoleon.", "with Napoleon")],
             [cut(2.4, 46.4, 16)],
             "sat",
             [fill("France", fr, 0.05, 9.5, "the court that owned the river", ease=0.6)],
             [ov(kind="label", text="France", region="France", a=0.3, b=3.0),
              ov(kind="medallion", src=nap, name="NAPOLEON", size=0.24, crop=crop_n,
                 pos=[0.74, 0.40], a=0.4, b=9.2, pid="napoleon"),
              ov(kind="medallion", src=jef, name="JEFFERSON", size=0.20, crop=crop_j,
                 pos=[0.24, 0.46], a=0.55, b=6.4, pid="jefferson")]),
        beat("b04_harbour", "setup",
             "The brief was one harbour, and ten million dollars.",
             [claus("The brief was one harbour,", "one harbour"),
              claus("and ten million dollars.", "ten million dollars")],
             [glide(1.25, 3.2, 46.8, 13)],
             "sat", [],
             [ov(kind="number", text="$10,000,000", sub="FOR ONE PORT",
                 count={"from": 0, "to": 10000000, "dur": 1.15, "fmt": "money"},
                 size_h=0.07, pos=[0.50, 0.20], a=0.25, b=3.0)]),
        beat("b05_offer", "turn",
             "He set the whole territory down beside the offer.",
             [claus("He set the whole territory", "the whole territory"),
              claus("down beside the offer.", "beside the offer")],
             [glide(1.3, 4.0, 46.2, 15)],
             "sat", [],
             [ov(kind="compare", src=LA, onto=BESIDE, col="#2E5FD6", fit=0.30,
                 detach=0.2, slide=1.0, a=0.2, b=3.2),
              ov(kind="label", text="LOUISIANA", geo=[8.6, 44.8], a=0.9, b=3.0)]),
        beat("b06_continent", "turn",
             "Back home it was a continent sitting on the young republic.",
             [claus("Back home it was a continent", "a whole continent"),
              claus("sitting on the young republic.", "on the republic")],
             [cut(-98.0, 40.0, 50)],
             "sat",
             [fill("Canada", br, 0.1, 6.6, "British North America, labelled on the wide map", ease=0.8),
              fill(EAST, us, 0.15, 6.6, "the United States as it stood in 1803", name="United States 1803", ease=0.8),
              fill("Mexico", sp, 0.2, 6.6, "Spanish land on the southern flank", ease=0.8),
              fill(LA, fr, 0.35, 6.4, "French Louisiana before the sale", name="Louisiana", ease=0.9)],
             [ov(kind="label", text="Britain", region="Canada", a=0.45, b=3.1),
              ov(kind="label", text="USA", geo=[-80.5, 37.2], a=0.55, b=3.1),
              ov(kind="label", text="Spain", geo=[-102.5, 24.5], a=0.65, b=3.1),
              ov(kind="label", text="Louisiana", geo=[-100, 38], a=0.8, b=3.1)]),
        beat("b07_huge", "turn",
             "Larger than the country that had hoped to buy a city.",
             [claus("Larger than the country", "larger than the country"),
              claus("that had hoped to buy a city.", "that wanted a city")],
             [glide(0.3, -99.0, 40.5, 48), glide(1.6, -96.0, 38.5, 44)],
             "sat", [],
             [ov(kind="display", text="HUGE", sub="THE TERRITORY", size_h=0.08,
                 pos=[0.5, 0.18], a=0.3, b=2.8)]),
        beat("b08_haiti", "setup",
             "The wealth that paid for it sat on Saint-Domingue.",
             [claus("The wealth that paid for it", "the wealth"),
              claus("sat on Saint-Domingue.", "on Saint-Domingue")],
             [cut(-72.3, 19.0, 14)],
             "sat",
             [fill("Haiti", fr, 0.1, 6.2, "Saint-Domingue, the island the fleet was sent to hold", ease=0.6)],
             [ov(kind="label", text="Saint-Domingue", geo=[-72.3, 19.0], a=0.35, b=3.0),
              ov(kind="prop", icon="palm_a", h=0.11, geo=[-73.4, 18.6], enter="rise", a=0.4, b=6.0, pid="palm"),
              ov(kind="prop", icon="palm_b", h=0.10, geo=[-71.2, 19.4], enter="rise", a=0.7, b=6.0)]),
        beat("b09_barrels", "setup",
             "Sugar and barrels, and an army that never held.",
             [claus("Sugar and barrels,", "sugar and barrels"),
              claus("and an army that never held.", "an army that failed")],
             [glide(1.3, -72.6, 18.7, 12)],
             "sat", [],
             [ov(kind="prop", icon="barrel_wood", h=0.09, geo=[-72.9, 18.9], enter="rise", a=0.25, b=2.8),
              ov(kind="prop", icon="barrel_wood_b", h=0.08, geo=[-71.8, 19.1], enter="rise", a=0.55, b=2.8)]),
        beat("b10_fleet", "turn",
             "A fleet left France to take the island back.",
             [claus("A fleet left France", "a fleet left France"),
              claus("to take the island back.", "to take it back")],
             [cut(-4.0, 46.0, 18)],
             "sat",
             [fill("France", fr, -0.2, 3.2, "carried: the fleet sails from this coast", ease=0.4)],
             [              ov(kind="prop", icon="warship", h=0.13, sea=True, enter="rise", pid="fleet1",
                 geo=FLEET[0], ride={"pts": FLEET, "dur": 2.4}, a=0.2, b=3.0),
              ov(kind="prop", icon="warship", h=0.11, sea=True, enter="rise", pid="fleet2",
                 geo=FLEET[0], ride={"pts": FLEET, "dur": 2.4, "delay": 0.28}, a=0.2, b=3.0),
              ov(kind="prop", icon="warship", h=0.10, sea=True, enter="rise", pid="fleet3",
                 geo=FLEET[0], ride={"pts": FLEET, "dur": 2.4, "delay": 0.5}, a=0.2, b=3.0)]),
        beat("b11_river", "turn",
             "Without the island, the river was the prize.",
             [claus("Without the island,", "without the island"),
              claus("the river was the prize.", "the river was the prize")],
             [cut(-91.5, 34.5, 22)],
             "sat",
             [fill(LA, fr, 0.05, 6.4, "Louisiana still French while the river is drawn", name="Louisiana", ease=0.5),
              fill(EAST, us, 0.1, 6.4, "the republic pressed against that river", name="United States 1803", ease=0.5)],
             [ov(kind="route", pts=RIVER, col="#F2C14E", w=0.008, reveal=1.5, flow=True,
                 stations=[{"geo": [-90.18, 38.63], "label": "ST. LOUIS"},
                           {"geo": [-90.07, 29.95], "label": "NEW ORLEANS"}],
                 a=0.25, b=6.6),
              ov(kind="prop", icon="warship", h=0.14, sea=True, enter="rise", pid="gulf",
                 geo=GULF[0], ride={"pts": GULF, "dur": 2.6}, a=0.4, b=3.2),
              ov(kind="label", text="Louisiana", geo=[-98, 36], a=0.5, b=3.0)]),
        beat("b12_border", "turn",
             "The western border of the republic was that water.",
             [claus("The western border", "the western border"),
              claus("of the republic was that water.", "was that water")],
             [glide(1.35, -90.4, 33.0, 20)],
             "sat", [],
             [ov(kind="label", text="USA", geo=[-84, 34.5], a=0.3, b=2.8)]),
        beat("b13_cash", "turn",
             "Napoleon needed cash more than a distant river.",
             [claus("Napoleon needed cash", "needed cash"),
              claus("more than a distant river.", "more than the river")],
             [glide(0.3, -82.0, 36.0, 34), glide(1.55, -70.0, 32.0, 42)],
             "sat",
             [fill("France", fr, 0.1, 3.2, "France, small, on the wide shot as the seller", ease=0.6)],
             [ov(kind="prop", icon="cash_stack", h=0.10, geo=[-55, 32], enter="rise", a=0.35, b=3.0),
              ov(kind="prop", icon="gold_ingots", h=0.08, geo=[-48, 28], enter="rise", a=0.6, b=3.0)]),
        beat("b14_price", "payoff",
             "He offered all of it for fifteen million dollars.",
             [claus("He offered all of it", "all of it"),
              claus("for fifteen million dollars.", "fifteen million dollars")],
             [cut(2.8, 46.6, 15)],
             "sat",
             [fill("France", fr, 0.05, 3.3, "the price is named in Paris", ease=0.45)],
             [ov(kind="number", text="$15,000,000", sub="THE WHOLE TERRITORY",
                 count={"from": 0, "to": 15000000, "dur": 1.2, "fmt": "money"},
                 size_h=0.075, pos=[0.50, 0.18], a=0.2, b=3.2),
              ov(kind="medallion", src=nap, name="NAPOLEON", size=0.22, crop=crop_n,
                 pos=[0.76, 0.42], a=0.35, b=3.1, pid="napoleon", enter="hold"),
              ov(kind="prop", icon="gold_ingots", h=0.09, geo=[2.2, 47.8], enter="rise", a=0.5, b=3.0)]),
        beat("b15_transfer", "payoff",
             "On the map, the territory changed hands.",
             [claus("On the map,", "on the map"),
              claus("the territory changed hands.", "changed hands")],
             [cut(-98.0, 39.0, 46)],
             "sat",
             [fill("Canada", br, 0.0, 6.5, "carried wide context", ease=0.3),
              fill(EAST, us, 0.0, 6.5, "the buyer", name="United States 1803"),
              fill("Mexico", sp, 0.0, 6.5, "Spanish flank, unchanged"),
              fill(LA, us, 0.35, 6.4, "Louisiana passes from France to the United States",
                   name="Louisiana", **{"from": fr, "transfer": {"dur": 1.5, "dir": "east"}})],
             [ov(kind="label", text="Louisiana", geo=[-100, 37.5], a=0.4, b=3.2),
              ov(kind="label", text="USA", geo=[-80, 37], a=0.5, b=3.2)]),
        beat("b16_cents", "payoff",
             "About four cents an acre. The country had doubled.",
             [claus("About four cents an acre.", "four cents an acre"),
              claus("The country had doubled.", "the country doubled")],
             [glide(0.25, -99.0, 39.5, 46), glide(1.55, -95.0, 37.5, 40)],
             "sat", [],
             [ov(kind="number", text="4¢", sub="AN ACRE",
                 count={"from": 0, "to": 4, "dur": 0.9, "fmt": "cents"},
                 size_h=0.09, pos=[0.5, 0.18], a=0.15, b=1.7),
              ov(kind="display", text="DOUBLED", sub="THE COUNTRY", size_h=0.07,
                 pos=[0.5, 0.34], a=1.7, b=3.3)]),
    ]
    return {
        "id": "louisiana_1803_remake",
        "title": "How the republic bought Louisiana",
        "format": "60s",
        "cam_range": "authored",
        "prop_density": 0,
        "projection": {"xs": 1.35},
        "grade": GRADE,
        "cam_policy": POLICY,
        "subjects": ["France", "Canada", "Mexico", "Haiti"],
        "ref_stats": {
            "duration": 101.0,
            "hard_cuts": 8,
            "zoom_range_x": 8.0,
            "wpm_windows": [[0, 160], [10, 158], [20, 162], [30, 155], [40, 160], [50, 158]],
            "note": "BmNSUb8HxCA contact sheet at 2.5s. Narration rewritten. yt-dlp blocked; clock is silent_timeline.",
        },
        "sources": [
            "NARA, Louisiana Purchase Treaty, 30 April 1803: 828,000 square miles, $15 million, about 4 cents an acre",
            "Office of the Historian, Louisiana Purchase: Monroe and Livingston were sent for New Orleans, offered the whole",
            "Portrait: Jacques-Louis David, Napoleon in his study, 1812, public domain",
            "Portrait: Rembrandt Peale, Thomas Jefferson, 1800, public domain",
        ],
        "basemap": {"plates": ["world_z4"]},
        "autodirect": {"props": False},
        "beats": beats,
    }


# A point in the north Atlantic the ending cutout slides toward, so the
# island floats above Europe the way the 78 s frame does.
NORTH = [[[-42, 50], [-22, 50], [-32, 62]]]
COAST_GL = [[-56.5, 60.2], [-52.0, 61.4], [-48.5, 63.2], [-46.2, 64.8]]


def greenland():
    """Shot order measured from ref_oTTBp0g4eXw.mp4 at 2 s (ffmpeg fps=1/2).

    0s wide Europe+Africa, 2s Denmark, 4–6s red Greenland with a leader,
    16s a ship on the southwest coast (985), 36s the year 1261 and Norway,
    42s Norway/Sweden/Denmark, 54s the Napoleonic break, 64s Greenland kept,
    72s 2009, 78s the island large over the Atlantic with Europe and Africa below.
    """
    red = "#E24B4B"
    pink = "#E25B7A"
    blue = "#2E6FD6"
    yellow = "#F0C43A"
    beats = [
        beat("b01_why", "hook",
             "Why does one of the smallest kingdoms hold so much ice?",
             [claus("Why does one of the smallest", "one of the smallest"),
              claus("kingdoms hold so much ice?", "hold so much ice")],
             [glide(0.1, -18, 42, 62), glide(1.5, -12, 38, 54)],
             "sat", [],
             []),
        beat("b02_denmark", "hook",
             "Denmark is a small patch on the edge of Europe.",
             [claus("Denmark is a small patch", "a small patch"),
              claus("on the edge of Europe.", "on the edge of Europe")],
             [glide(1.2, 10.5, 56.2, 8)],
             "sat",
             [fill("Denmark", pink, 0.2, 6.5, "the small kingdom the film names first", ease=0.6)],
             [ov(kind="label", text="Denmark", region="Denmark", a=0.45, b=3.2)]),
        beat("b03_largest", "hook",
             "And it holds the largest island on earth.",
             [claus("And it holds the largest", "the largest island"),
              claus("island on earth.", "on earth")],
             [glide(0.3, -42, 70, 22), glide(1.5, -28, 62, 32)],
             "sat",
             [fill("Greenland", red, 0.15, 5.5, "the island, lit as the claim is made", ease=0.7)],
             [ov(kind="label", text="Greenland", geo=[-42, 72], a=0.4, b=3.2),
              ov(kind="label", text="Denmark", leader=[10.2, 56.2], pos=[0.70, 0.70], a=0.7, b=3.0)]),
        beat("b04_985", "setup",
             "In 985 a ship reached the southwest coast.",
             [claus("In 985 a ship reached", "in 985 a ship"),
              claus("the southwest coast.", "the southwest coast")],
             [glide(1.3, -50, 62.5, 14)],
             "sat",
             [fill("Greenland", red, -0.1, 3.4, "carried under the arrival", ease=0.3)],
             [ov(kind="number", text="985", sub="A LANDING",
                 count={"from": 900, "to": 985, "dur": 0.8, "fmt": "year"},
                 size_h=0.08, pos=[0.5, 0.16], a=0.2, b=2.8),
              ov(kind="prop", icon="warship", h=0.14, sea=True, enter="rise",
                 geo=COAST_GL[0], ride={"pts": COAST_GL, "dur": 2.4}, a=0.35, b=3.1)]),
        beat("b05_1261", "turn",
             "In 1261 the island was written into Norway.",
             [claus("In 1261 the island", "in 1261"),
              claus("was written into Norway.", "written into Norway")],
             [glide(1.35, -5, 67, 30)],
             "sat",
             [fill("Norway", blue, 0.25, 6.2, "Norway, the crown Greenland joined", ease=0.7),
              fill("Greenland", "#E7E0CC", 0.1, 3.2, "the island still pale while the year counts", ease=0.4)],
             [ov(kind="number", text="1261", sub="WITH NORWAY",
                 count={"from": 1200, "to": 1261, "dur": 0.9, "fmt": "year"},
                 size_h=0.09, pos=[0.28, 0.22], a=0.25, b=3.0),
              ov(kind="label", text="Norway", region="Norway", a=0.6, b=3.0)]),
        beat("b06_union", "turn",
             "Norway, Sweden and Denmark later shared one crown.",
             [claus("Norway, Sweden and Denmark", "three kingdoms"),
              claus("later shared one crown.", "one crown")],
             [glide(1.3, 15, 63, 18)],
             "sat",
             [fill("Norway", blue, 0.05, 3.4, "Norway in the union", ease=0.5),
              fill("Sweden", yellow, 0.25, 3.4, "Sweden beside it", ease=0.55),
              fill("Denmark", red, 0.45, 3.4, "Denmark, the small red kingdom", ease=0.55)],
             [ov(kind="label", text="Norway", region="Norway", a=0.35, b=3.0),
              ov(kind="label", text="Sweden", region="Sweden", a=0.55, b=3.0),
              ov(kind="label", text="Denmark", region="Denmark", a=0.75, b=3.0)]),
        beat("b07_wars", "turn",
             "The Napoleonic wars broke that union apart.",
             [claus("The Napoleonic wars broke", "the wars broke"),
              claus("that union apart.", "the union apart")],
             [glide(1.3, 14, 62, 16)],
             "sat",
             [fill("Norway", blue, -0.1, 3.2, "carried"),
              fill("Sweden", yellow, -0.1, 3.2, "carried"),
              fill("Denmark", red, 0.2, 3.3, "Denmark holds on",
                   **{"from": pink, "transfer": {"dur": 1.1, "dir": "south"}})],
             [ov(kind="number", text="1814", sub="THE BREAK",
                 count={"from": 1803, "to": 1814, "dur": 0.7, "fmt": "year"},
                 size_h=0.08, pos=[0.5, 0.16], a=0.3, b=2.8)]),
        beat("b08_kept", "payoff",
             "When the union split, Denmark kept Greenland.",
             [claus("When the union split,", "the union split"),
              claus("Denmark kept Greenland.", "Denmark kept Greenland")],
             [glide(1.35, -40, 72, 20)],
             "sat",
             [fill("Greenland", red, 0.3, 3.4, "the island stays with Denmark",
                   **{"from": "#E7E0CC", "transfer": {"dur": 1.2, "dir": "radial"}})],
             [ov(kind="label", text="Greenland", region="Greenland", a=0.7, b=3.0)]),
        beat("b09_2009", "payoff",
             "Self-rule arrived only in 2009.",
             [claus("Self-rule arrived", "self-rule arrived"),
              claus("only in 2009.", "only in 2009")],
             [glide(1.3, -42, 73, 16)],
             "sat",
             [fill("Greenland", red, -0.1, 3.3, "carried", ease=0.3)],
             [ov(kind="number", text="2009", sub="SELF-RULE",
                 count={"from": 1944, "to": 2009, "dur": 0.85, "fmt": "year"},
                 size_h=0.09, pos=[0.5, 0.18], a=0.25, b=3.0)]),
        beat("b10_wide", "payoff",
             "The island still looms over the little kingdom.",
             [claus("The island still looms", "still looms"),
              claus("over the little kingdom.", "over the little kingdom")],
             [glide(0.4, -20, 48, 58), glide(1.6, -15, 40, 52)],
             "sat",
             [fill("Denmark", pink, 0.15, 3.3, "the kingdom, small, under the island", ease=0.5)],
             [ov(kind="compare", src="Greenland", onto=NORTH, col=red, fit=0.46,
                 detach=0.15, slide=1.1, a=0.2, b=3.4),
              ov(kind="label", text="Denmark", region="Denmark", a=0.8, b=3.2)]),
    ]
    return {
        "id": "greenland_denmark_remake",
        "title": "Why the Danish crown holds Greenland",
        "format": "80s",
        "cam_range": "authored",
        "prop_density": 0,
        "projection": {"xs": 1.25},
        "grade": {"land": [168, 158, 132], "sea": [46, 110, 128]},
        "cam_policy": POLICY,
        "subjects": ["Greenland", "Denmark", "Norway", "Sweden"],
        "ref_stats": {
            "duration": 80.8,
            "hard_cuts": 4,
            "zoom_range_x": 8.0,
            "wpm_windows": [[0, 155], [10, 160], [20, 158], [30, 162], [40, 156]],
            "note": "Shot list from ffmpeg frames of ref_oTTBp0g4eXw.mp4 every 2s. See SHOTS.md.",
        },
        "sources": [
            "Greenland entered the Norwegian realm in 1261",
            "Kalmar Union, then the Napoleonic settlement: Denmark kept Greenland",
            "Self-rule, 2009",
            "The island is about 2.16 million km²",
        ],
        "basemap": {"plates": ["world_z4"]},
        "autodirect": {"props": False},
        "beats": beats,
    }



def emit(story, folder):
    ep = EP / folder
    (ep / "out").mkdir(parents=True, exist_ok=True)
    tl = stagecraft.silent_timeline(story)
    # park the hint clock on the silent timeline so sheets can align
    t = 0.0
    for b, tb in zip(story["beats"], tl["beats"]):
        b["t_hint"] = [round(tb["t0"], 3), round(tb["t1"], 3)]
    (ep / "story_v2.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))
    (ep / "out" / "master_timeline.json").write_text(json.dumps(tl, indent=1))
    print(folder, "beats", len(story["beats"]), "total", tl["total"], "wpm", tl["wpm"])


def main():
    import full_shots
    emit(full_shots.louisiana(), "louisiana_remake")
    emit(full_shots.greenland(), "greenland_remake")


if __name__ == "__main__":
    main()
