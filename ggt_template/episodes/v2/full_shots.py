"""Full-length remakes. Every beat window is a row of SHOTS.md.

`t` is absolute seconds on the reference clock. The silent timeline pins to it.
"""
from __future__ import annotations

US, FR, BR, SP = "#3EC8D8", "#2E5FD6", "#D23B3B", "#E08A32"
RED, PINK, BLUE, YELLOW = "#E24B4B", "#E25B7A", "#2E6FD6", "#F0C43A"
NAP = "portraits/napoleon_david_tuileries.jpg"
JEF = "portraits/jefferson_peale_1800.jpg"
CROP_N, CROP_J = [0.33, 0.0, 0.34, 0.20], [0.08, 0.0, 0.84, 0.70]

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
LA = [[
    [-89.4, 29.1], [-89.2, 31.2], [-90.6, 33.4], [-91.3, 35.4],
    [-90.1, 38.2], [-89.8, 42.4], [-89.4, 47.2], [-97.0, 49.0],
    [-106.0, 49.0], [-114.0, 49.0], [-111.5, 42.5], [-108.5, 37.2],
    [-105.5, 32.2], [-102.8, 29.2], [-97.2, 25.9], [-93.6, 29.2],
    [-91.0, 29.0], [-89.4, 29.1],
]]
BESIDE = [[[7.2, 46.2], [10.4, 46.2], [8.8, 48.6]]]
COAST = [[-75.2, 36.6], [-73.0, 37.6], [-68.5, 40.2]]
OCEAN = [[-68.5, 40.2], [-50.0, 44.0], [-30.0, 46.5], [-12.0, 47.0], [-5.0, 45.4]]
FLEET = [[-5.2, 45.6], [-12.0, 43.0], [-20.0, 39.0], [-28.0, 34.0]]
RIVER = [[-90.2, 38.6], [-90.1, 36.2], [-90.6, 33.8], [-91.1, 32.2],
         [-90.7, 30.4], [-90.05, 29.95]]
NORTH = [[[-42, 50], [-22, 50], [-32, 62]]]
GL_COAST = [[-56.5, 60.2], [-52.0, 61.4], [-48.5, 63.2], [-46.2, 64.8]]

POLICY = {
    "long_hold_s": 8.0, "sub_gap_s": 4.5, "sub_max": 1,
    "burst_max": 1.2, "burst_min": 0.4, "target_dv": 2.2, "target_zj": 1.0, "size": True,
}


def cl(say, cap):
    return {"say": say, "cap": cap}


def g(t, lon, lat, hd):
    return [round(t, 2), lon, lat, hd, "glide"]


def cut(lon, lat, hd):
    return [0.06, lon, lat, hd, "cut"]


def cruise(lon, lat, hd, t=1.15):
    """Arrive by one eased pan and zoom across the whole gap from the last frame."""
    return [round(t, 2), lon, lat, hd, "cruise"]


def beat(i, t0, t1, say, clauses, moves, fills, overlays, state="sat", role="setup"):
    return {
        "id": i, "role": role, "say": say, "t": [round(t0, 2), round(t1, 2)],
        "clauses": clauses, "cam": {"moves": moves},
        "plate": {"state": state, "fills": fills}, "overlays": overlays,
    }


def fill(region, col, a, b, why, **extra):
    d = {"region": region, "col": col, "a": a, "b": b, "alpha": 0.66, "why": why}
    d.update(extra)
    return d


def ship(pid, pts, a, b, h=0.16, delay=0, dur=2.4):
    return {"kind": "prop", "icon": "sailing_ship", "h": h, "pid": pid, "sea": True,
            "enter": "rise", "geo": pts[0], "ride": {"pts": pts, "dur": dur, "delay": delay},
            "a": a, "b": b}


def _chain(rows, end):
    t = 0.0
    out = []
    for row in rows:
        dur = row[0]
        out.append((t, round(t + dur, 2), row))
        t = round(t + dur, 2)
    if abs(t - end) > 0.05:
        raise SystemExit(f"shot clock {t} != {end}")
    return out


def louisiana():
    # durations tile 0..100.92 and follow SHOTS.md
    rows = _chain([
        (2.2, "b01_envoys", "hook"),
        (2.2, "b02_arrive", "setup"),
        (3.0, "b03_board", "setup"),
        (3.0, "b04_cutout", "setup"),
        (2.2, "b05_price", "setup"),
        (2.0, "b06_arrows", "setup"),
        (2.5, "b07_britain", "turn"),
        (2.5, "b08_empire", "turn"),
        (3.0, "b09_colors", "turn"),
        (3.0, "b10_compass", "turn"),
        (3.0, "b11_bubble", "turn"),
        (3.0, "b12_push", "setup"),
        (3.0, "b13_domingue", "setup"),
        (2.6, "b14_sugar", "setup"),
        (2.6, "b15_town", "setup"),
        (3.0, "b16_field", "turn"),
        (2.6, "b17_field2", "turn"),
        (2.4, "b18_lost", "turn"),
        (2.4, "b19_ocean", "turn"),
        (3.0, "b20_fleet", "turn"),
        (3.2, "b21_camp", "turn"),
        (2.6, "b22_dark", "turn"),
        (3.0, "b23_portrait", "turn"),
        (3.0, "b24_arrow", "payoff"),
        (3.0, "b25_arrow2", "payoff"),
        (3.0, "b26_bolt", "payoff"),
        (3.0, "b27_orleans", "payoff"),
        (2.6, "b28_1803", "payoff"),
        (2.6, "b29_ten", "payoff"),
        (2.4, "b30_world", "payoff"),
        (2.6, "b31_far", "payoff"),
        (2.6, "b32_whole", "payoff"),
        (3.0, "b33_meet", "payoff"),
        (3.0, "b34_fifteen", "payoff"),
        (2.8, "b35_sold", "payoff"),
        (2.0, "b36_flash", "payoff"),
        (3.32, "b37_cents", "payoff"),
    ], 100.92)
    by = {r[2][1]: (r[0], r[1]) for r in rows}

    def w(name):
        return by[name]

    # four colours stay from the continent shot through the sold card
    a_col = w("b09_colors")[0]
    hold = round(w("b35_sold")[1] - a_col, 2)
    beats = []

    def add(name, say, clauses, moves, fills, overlays, state="sat", role=None):
        t0, t1 = w(name)
        beats.append(beat(name, t0, t1, say, clauses, moves, fills, overlays, state,
                          role or name.split("_")[0]))

    add("b01_envoys", "Jefferson sent two envoys sailing from the coast.",
        [cl("Jefferson sent two envoys sailing from the coast.", "two envoys sail")],
        [g(0.1, -80, 36.2, 24), g(1.3, -76, 37.4, 20)],
        [fill(EAST, US, 0.1, 4.2, "the republic they leave", name="United States 1803", ease=0.6)],
        [{"kind": "label", "text": "USA", "geo": [-80, 37.2], "a": 0.3, "b": 2.0},
         {"kind": "medallion", "src": JEF, "name": "JEFFERSON", "size": 0.2, "crop": CROP_J,
          "pos": [0.28, 0.4], "a": 0.35, "b": 2.0},
         ship("envoy", COAST, 0.3, 2.1, dur=1.8)])
    add("b02_arrive", "The ship comes ashore to meet with Napoleon.",
        [cl("The ship comes ashore to meet with Napoleon.", "to meet Napoleon")],
        [cruise(2.2, 46.6, 16)],
        [fill("France", FR, 0.05, 12.0, "France, where the offer is made", ease=0.55)],
        [ship("envoy2", OCEAN, 0.05, 2.1, dur=1.6),
         {"kind": "medallion", "src": NAP, "name": "NAPOLEON", "size": 0.22, "crop": CROP_N,
          "pos": [0.74, 0.4], "a": 0.4, "b": 8.5, "pid": "napoleon"},
         {"kind": "label", "text": "France", "region": "France", "a": 0.3, "b": 2.0}])
    add("b03_board", "A map board shows the one city they came to buy.",
        [cl("A map board shows the one city they came to buy.", "one city")],
        [g(0.2, 2.6, 46.8, 15), g(1.6, 3.4, 47.0, 13)],
        [],
        [{"kind": "card", "face": "board", "pos": [0.48, 0.4], "a": 0.2, "b": 5.8}])
    add("b04_cutout", "He sets the whole territory down beside that offer.",
        [cl("He sets the whole territory down beside that offer.", "the whole territory")],
        [g(0.3, 4.2, 46.4, 15), g(1.6, 5.0, 46.2, 14)],
        [],
        [{"kind": "compare", "src": LA, "onto": BESIDE, "col": FR, "fit": 0.28,
          "detach": 0.15, "slide": 0.9, "a": 0.25, "b": 2.8},
         {"kind": "label", "text": "Louisiana", "geo": [8.8, 44.6], "a": 0.8, "b": 2.6}])
    add("b05_price", "The talk is still about one price for one harbour.",
        [cl("The talk is still about one price for one harbour.", "one price")],
        [g(0.3, 3.0, 46.6, 14), g(1.2, 2.4, 46.8, 15)],
        [],
        [{"kind": "number", "text": "$10,000,000", "sub": "ONE HARBOUR",
          "count": {"from": 0, "to": 10000000, "dur": 1.0, "fmt": "money"},
          "size_h": 0.055, "pos": [0.5, 0.18], "a": 0.2, "b": 2.0}])
    add("b06_arrows", "From the beginning the bargain pointed back across the sea.",
        [cl("From the beginning the bargain pointed back across the sea.", "back across the sea")],
        [g(0.2, 0.0, 46.0, 18), g(1.1, -2.0, 46.4, 20)],
        [],
        [{"kind": "route", "pts": [[2.4, 46.5], [-4.0, 45.5], [-10.0, 44.0]],
          "col": "#FFFFFF", "head": True, "reveal": 0.8, "a": 0.2, "b": 1.8}])
    add("b07_britain", "Britain is the red land they would rather not fight.",
        [cl("Britain is the red land they would rather not fight.", "rather not fight")],
        [cruise(-2.0, 54.0, 14)],
        [fill("United Kingdom", BR, 0.1, 2.4, "Britain, the rival across the channel", ease=0.5)],
        [{"kind": "label", "text": "Britain", "region": "United Kingdom", "a": 0.35, "b": 2.3}])
    add("b08_empire", "France itself is the wide blue empire behind the offer.",
        [cl("France itself is the wide blue empire behind the offer.", "the wide empire")],
        [cruise(2.5, 46.5, 18)],
        [fill("France", FR, 0.05, 2.4, "the empire, pulled wide", ease=0.45)],
        [{"kind": "label", "text": "France", "region": "France", "a": 0.3, "b": 2.2}])
    add("b09_colors", "Back across the ocean the four colours fill the continent.",
        [cl("Back across the ocean the four colours fill the continent.", "four colours")],
        [cruise(-98, 40, 48, 1.4)],
        [fill("Canada", BR, 0.05, hold, "British North America", ease=0.6),
         fill(EAST, US, 0.1, hold, "the United States in 1803", name="United States 1803", ease=0.6),
         fill("Mexico", SP, 0.15, hold, "Spanish land to the south", ease=0.6),
         fill(LA, FR, 0.2, hold, "Louisiana stays French blue until the sale is marked",
              name="Louisiana", ease=0.7)],
        [{"kind": "label", "text": "Britain", "region": "Canada", "a": 0.4, "b": 2.8},
         {"kind": "label", "text": "USA", "geo": [-80, 36.5], "a": 0.5, "b": 2.8},
         {"kind": "label", "text": "Spain", "geo": [-102, 24], "a": 0.6, "b": 2.8},
         {"kind": "label", "text": "Louisiana", "geo": [-100, 38], "a": 0.7, "b": 2.8},
         {"kind": "card", "face": "compass", "geo": [-96, 35], "a": 0.8, "b": 5.5}])
    add("b10_compass", "The compass holds on that huge territory.",
        [cl("The compass holds on that huge territory.", "a huge territory")],
        [g(0.3, -97, 39, 46), g(1.6, -95, 38, 44)], [], [])
    add("b11_bubble", "He pictures the same map, and it is not the key.",
        [cl("He pictures the same map, and it is not the key.", "not the key")],
        [g(0.3, -90, 36, 36), g(1.5, -88, 34, 32)], [],
        [{"kind": "compare", "src": LA, "onto": [[[-92, 32], [-86, 32], [-89, 38]]],
          "col": FR, "fit": 0.22, "detach": 0.1, "slide": 0.6, "a": 0.2, "b": 2.8}])
    add("b12_push", "The story pushes south, toward a richer island.",
        [cl("The story pushes south, toward a richer island.", "a richer island")],
        [g(0.2, -84, 28, 28), g(1.6, -78, 22, 16)], [],
        [{"kind": "route", "pts": [[-80, 25], [-74, 20], [-72.3, 19]], "head": True,
          "col": "#FFFFFF", "reveal": 0.9, "a": 0.2, "b": 2.8}])
    add("b13_domingue", "That island is Saint-Domingue, and it is finally named.",
        [cl("That island is Saint-Domingue, and it is finally named.", "Saint-Domingue")],
        [g(0.3, -74, 20, 12), g(1.5, -72.6, 19.2, 8)],
        [fill("Haiti", FR, 0.1, 2.8, "Saint-Domingue, still French blue", ease=0.5)],
        [{"kind": "label", "text": "Saint-Domingue", "geo": [-72.3, 19.0], "a": 0.4, "b": 2.8}])
    add("b14_sugar", "They grew sugar on massive plantations across the island.",
        [cl("They grew sugar on massive plantations across the island.", "massive plantations")],
        [cruise(-71.6, 18.7, 7.4, 1.3)],
        [],
        [{"kind": "prop", "icon": "palm_a", "h": 0.1, "geo": [-73.4, 19.6], "a": 0.2, "b": 2.4},
         {"kind": "prop", "icon": "barrel_wood", "h": 0.08, "geo": [-72.2, 19.0], "a": 0.4, "b": 2.4},
         {"kind": "prop", "icon": "barrel_wood_b", "h": 0.07, "geo": [-70.8, 18.7], "a": 0.6, "b": 2.4}],
        state="photo")
    add("b15_town", "A town of people sat in the middle of those fields.",
        [cl("A town of people sat in the middle of those fields.", "a town of people")],
        [g(0.2, -72.0, 18.8, 5.6), g(1.3, -72.4, 19.0, 4.4)], [],
        [{"kind": "prop", "icon": "palm_b", "h": 0.11, "geo": [-72.4, 19.1], "a": 0.15, "b": 2.4},
         {"kind": "prop", "icon": "barrel_wood_b", "h": 0.09, "geo": [-72.15, 18.95], "a": 0.4, "b": 2.4}],
        state="photo")
    add("b16_field", "The picture leaves the map for the people in the field.",
        [cl("The picture leaves the map for the people in the field.", "people in the field")],
        [cut(-72.3, 18.9, 2.0), g(1.5, -72.1, 18.85, 2.3)], [],
        [{"kind": "card", "face": "insert", "scene": "field", "a": 0.05, "b": 5.5}])
    add("b17_field2", "They were the ones who rose, and the colony slipped.",
        [cl("They were the ones who rose, and the colony slipped.", "the colony slipped")],
        [g(0.2, -72.3, 18.9, 2.0), g(1.2, -72.2, 18.85, 1.9)], [], [])
    add("b18_lost", "France lost control of Saint-Domingue for good.",
        [cl("France lost control of Saint-Domingue for good.", "lost control")],
        [cut(-72.5, 19.0, 6)],
        [fill("Haiti", FR, 0.1, 2.3, "the island France could not hold", ease=0.4)],
        [{"kind": "label", "text": "Saint-Domingue", "geo": [-72.3, 19], "a": 0.3, "b": 2.2}])
    add("b19_ocean", "Napoleon looked at an ocean he could not easily cross.",
        [cl("Napoleon looked at an ocean he could not easily cross.", "an ocean between")],
        [cruise(-45, 32, 36, 1.4)], [], [])
    add("b20_fleet", "A fleet of sailing ships left France for the island.",
        [cl("A fleet of sailing ships left France for the island.", "a fleet left France")],
        [cruise(-6, 46, 16)],
        [fill("France", FR, 0.05, 2.8, "the coast the fleet leaves", ease=0.4)],
        [ship("f1", FLEET, 0.15, 2.8, h=0.14, dur=2.2),
         ship("f2", FLEET, 0.15, 2.8, h=0.12, delay=0.35, dur=2.2),
         ship("f3", FLEET, 0.15, 2.8, h=0.11, delay=0.6, dur=2.2)])
    add("b21_camp", "The army met palms, fever, and a fight it could not finish.",
        [cl("The army met palms, fever, and a fight it could not finish.", "fever and a fight")],
        [cut(-72.3, 18.9, 2)], [],
        [{"kind": "card", "face": "insert", "scene": "camp", "a": 0.05, "b": 3.0}])
    add("b22_dark", "The map goes dark while that failure sinks in.",
        [cl("The map goes dark while that failure sinks in.", "the map goes dark")],
        [cut(-72, 19, 8), g(1.3, -72.4, 19.2, 9)], [], [], state="night")
    add("b23_portrait", "A portrait of Napoleon, and the island is suddenly lost.",
        [cl("A portrait of Napoleon, and the island is suddenly lost.", "suddenly lost")],
        [cruise(-72.2, 19.0, 7)],
        [fill("Haiti", "#3CAA6A", 0.15, 2.8, "Haiti, no longer a French hold", ease=0.5)],
        [{"kind": "medallion", "src": NAP, "name": "NAPOLEON", "size": 0.28, "crop": CROP_N,
          "pos": [0.32, 0.4], "a": 0.25, "b": 2.8}])
    add("b24_arrow", "The four colours return, and an arrow runs the river.",
        [cl("The four colours return, and an arrow runs the river.", "along the river")],
        [cruise(-91, 35, 22, 1.3)], [],
        [{"kind": "route", "pts": RIVER[:4], "head": True, "col": "#FFFFFF",
          "reveal": 1.0, "a": 0.2, "b": 5.8},
         {"kind": "label", "text": "Louisiana", "geo": [-98, 36], "a": 0.4, "b": 2.8},
         {"kind": "label", "text": "USA", "geo": [-82, 34], "a": 0.5, "b": 2.8}])
    add("b25_arrow2", "That water was the western border of the republic.",
        [cl("That water was the western border of the republic.", "the western border")],
        [cruise(-90.2, 31.5, 12, 1.2)], [], [])
    add("b26_bolt", "A lightning stroke runs the river down to the gulf.",
        [cl("A lightning stroke runs the river down to the gulf.", "down to the gulf")],
        [g(0.2, -90.6, 34, 18), g(1.6, -90.3, 31, 14)], [],
        [{"kind": "route", "look": "bolt", "pts": RIVER, "reveal": 1.3,
          "a": 0.15, "b": 5.8}])
    add("b27_orleans", "The stroke ends at New Orleans, which belonged to France.",
        [cl("The stroke ends at New Orleans, which belonged to France.", "New Orleans")],
        [g(0.3, -90.2, 30.6, 8), g(1.5, -90.1, 29.9, 6)], [],
        [{"kind": "label", "text": "New Orleans", "geo": [-90.07, 29.95], "a": 0.4, "b": 2.8},
         ship("gulf", [[-89.2, 28.6], [-89.6, 29.1], [-89.9, 29.4]], 0.3, 2.6, h=0.14, dur=2.0)])
    add("b28_1803", "In 1803 President Jefferson still wanted only the port.",
        [cl("In 1803 President Jefferson still wanted only the port.", "in 1803")],
        [g(0.2, -92, 34, 24), g(1.3, -90, 33, 22)], [],
        [{"kind": "number", "text": "1803", "sub": "THE YEAR",
          "count": {"from": 1790, "to": 1803, "dur": 0.7, "fmt": "year"},
          "size_h": 0.08, "pos": [0.5, 0.16], "a": 0.15, "b": 2.4},
         {"kind": "medallion", "src": JEF, "name": "JEFFERSON", "size": 0.2, "crop": CROP_J,
          "pos": [0.28, 0.42], "a": 0.35, "b": 2.4}])
    add("b29_ten", "He had sent them with ten million dollars for that city.",
        [cl("He had sent them with ten million dollars for that city.", "ten million dollars")],
        [g(0.2, -94, 36, 28), g(1.3, -96, 37, 30)], [],
        [{"kind": "number", "text": "$10,000,000", "sub": "FOR THE PORT",
          "count": {"from": 0, "to": 10000000, "dur": 1.0, "fmt": "money"},
          "size_h": 0.05, "pos": [0.55, 0.2], "a": 0.2, "b": 2.4},
         {"kind": "prop", "icon": "cash_stack", "h": 0.11, "geo": [-88, 30], "a": 0.4, "b": 2.4}])
    add("b30_world", "On the world map the territory is far from Paris.",
        [cl("On the world map the territory is far from Paris.", "far from Paris")],
        [cruise(-40, 28, 70, 1.2)],
        [fill("France", FR, 0.1, 2.3, "France, small, on the world shot", ease=0.4)],
        [{"kind": "label", "text": "France", "region": "France", "a": 0.4, "b": 2.2}])
    add("b31_far", "It was too far away to defend, and everyone saw it.",
        [cl("It was too far away to defend, and everyone saw it.", "too far away")],
        [cruise(-96, 38, 42)], [],
        [{"kind": "route", "pts": [[-90, 40], [-70, 42], [-40, 45], [2, 47]],
          "head": True, "col": "#F2C14E", "reveal": 1.1, "a": 0.15, "b": 2.4}])
    add("b32_whole", "So he offered the entire territory, not the one city.",
        [cl("So he offered the entire territory, not the one city.", "the entire territory")],
        [g(0.2, -98, 39, 46), g(1.4, -96, 38, 44)], [],
        [{"kind": "label", "text": "Louisiana", "geo": [-100, 37], "a": 0.3, "b": 2.4}])
    add("b33_meet", "The envoys are back in the room, staring at the shape.",
        [cl("The envoys are back in the room, staring at the shape.", "back in the room")],
        [cruise(3.0, 46.5, 15)],
        [fill("France", FR, 0.05, 5.8, "Paris, for the second offer", ease=0.4)],
        [{"kind": "compare", "src": LA, "onto": BESIDE, "col": FR, "fit": 0.26,
          "detach": 0.1, "slide": 0.7, "a": 0.2, "b": 2.8},
         {"kind": "medallion", "src": NAP, "name": "NAPOLEON", "size": 0.2, "crop": CROP_N,
          "pos": [0.76, 0.42], "a": 0.3, "b": 2.8},
         {"kind": "prop", "icon": "gold_ingots", "h": 0.09, "geo": [1.2, 47.2], "a": 0.5, "b": 2.8}])
    add("b34_fifteen", "Fifteen million dollars for all of it, on the spot.",
        [cl("Fifteen million dollars for all of it, on the spot.", "fifteen million")],
        [g(0.2, 2.8, 46.6, 14), g(1.4, 3.2, 46.4, 13)], [],
        [{"kind": "number", "text": "$15,000,000", "sub": "THE WHOLE TERRITORY",
          "count": {"from": 0, "to": 15000000, "dur": 1.1, "fmt": "money"},
          "size_h": 0.05, "pos": [0.5, 0.18], "a": 0.15, "b": 2.8}])
    add("b35_sold", "Louisiana stays blue, and a sold card is planted on it.",
        [cl("Louisiana stays blue, and a sold card is planted on it.", "a sold card")],
        [cruise(-98, 39, 46)], [],
        [{"kind": "card", "face": "sold", "text": "SOLD", "geo": [-98, 36], "a": 0.25, "b": 2.6},
         {"kind": "label", "text": "Louisiana", "geo": [-104, 40], "a": 0.3, "b": 2.6},
         {"kind": "label", "text": "USA", "geo": [-80, 36], "a": 0.4, "b": 2.6}])
    add("b36_flash", "A white flash clears the plate for the last number.",
        [cl("A white flash clears the plate for the last number.", "a white flash")],
        [g(0.1, -96, 38, 44)], [],
        [{"kind": "flash", "a": 0.15, "b": 0.7, "peak": 0.92}])
    add("b37_cents", "For just four cents an acre, the country had doubled.",
        [cl("For just four cents an acre, the country had doubled.", "four cents an acre")],
        [g(0.3, -97, 38.5, 44), g(1.8, -95, 37.5, 40)], [],
        [{"kind": "number", "text": "4¢", "sub": "AN ACRE",
          "count": {"from": 0, "to": 4, "dur": 0.9, "fmt": "cents"},
          "size_h": 0.09, "pos": [0.5, 0.2], "a": 0.3, "b": 3.2}])
    return _wrap("louisiana_1803_remake", "How the republic bought Louisiana", "60s",
                 beats, ["France", "Canada", "Mexico", "Haiti", "United Kingdom"],
                 {"land": [188, 164, 114], "sea": [72, 142, 150]}, 1.35,
                 {"duration": 100.92, "hard_cuts": 14, "zoom_range_x": 60,
                  "wpm_windows": [[i, 210] for i in range(0, 101, 10)],
                  "note": "Windows match SHOTS.md / ref_BmNSUb8HxCA.mp4."},
                 ["NARA, Louisiana Purchase Treaty, 30 April 1803",
                  "Portrait: David, Napoleon in his study, public domain",
                  "Portrait: Rembrandt Peale, Jefferson, 1800, public domain"])


def greenland():
    rows = _chain([
        (3.2, "b01_why", "hook"),
        (2.2, "b02_denmark", "hook"),
        (2.4, "b03_island", "hook"),
        (3.2, "b04_hold", "hook"),
        (2.6, "b05_vikings", "setup"),
        (2.4, "b06_already", "setup"),
        (2.4, "b07_canada", "setup"),
        (2.4, "b08_north", "setup"),
        (2.6, "b09_985", "setup"),
        (3.6, "b10_snow", "setup"),
        (2.4, "b11_snow2", "setup"),
        (2.6, "b12_sign", "setup"),
        (2.4, "b13_settlers", "setup"),
        (2.6, "b14_norse", "turn"),
        (3.0, "b15_1261", "turn"),
        (2.6, "b16_spread", "turn"),
        (3.2, "b17_three", "turn"),
        (4.4, "b18_crown", "turn"),
        (2.6, "b19_crown2", "turn"),
        (2.4, "b20_title", "turn"),
        (4.2, "b21_break", "turn"),
        (2.8, "b22_break2", "turn"),
        (2.6, "b23_kept", "payoff"),
        (2.6, "b24_1944", "payoff"),
        (2.4, "b25_faroe", "payoff"),
        (2.6, "b26_2009", "payoff"),
        (2.4, "b27_face", "payoff"),
        (2.4, "b28_left", "payoff"),
        (3.577, "b29_wide", "payoff"),
    ], 80.78)
    by = {r[2][1]: (r[0], r[1]) for r in rows}

    def w(name):
        return by[name]

    beats = []

    def add(name, say, clauses, moves, fills, overlays, state="sat"):
        t0, t1 = w(name)
        beats.append(beat(name, t0, t1, say, clauses, moves, fills, overlays, state))

    add("b01_why", "Why does such a small kingdom hold so much of the north?",
        [cl("Why does such a small kingdom hold so much of the north?", "why does")],
        [g(0.15, -30, 48, 74), g(1.3, -26, 44, 70)], [], [])
    add("b02_denmark", "Denmark is only a small patch on the edge of Europe.",
        [cl("Denmark is only a small patch on the edge of Europe.", "a small patch")],
        [cruise(10.5, 56.2, 7, 1.3)],
        [fill("Denmark", PINK, 0.15, 4.4, "the small kingdom named first", ease=0.55)],
        [{"kind": "label", "text": "Denmark", "region": "Denmark", "a": 0.35, "b": 2.0}])
    add("b03_island", "It holds the largest island, and a line points home.",
        [cl("It holds the largest island, and a line points home.", "the largest island")],
        [cruise(-30, 62, 30, 1.5)],
        [fill("Greenland", RED, 0.15, 4.4, "the island lights as the claim is made", ease=0.8)],
        [{"kind": "label", "text": "Greenland", "geo": [-44, 72], "a": 0.35, "b": 2.2},
         {"kind": "label", "text": "Denmark", "leader": [10.2, 56.2], "pos": [0.72, 0.72],
          "a": 0.6, "b": 2.2}])
    add("b04_hold", "The red island holds while the line to Denmark stays.",
        [cl("The red island holds while the line to Denmark stays.", "the red island holds")],
        [g(0.2, -36, 66, 26), g(1.2, -34, 67, 24)], [], [])
    add("b05_vikings", "With the Vikings, people were already living on this coast.",
        [cl("With the Vikings, people were already living on this coast.", "with the Vikings")],
        [g(0.2, -48, 62, 12), g(1.3, -46, 63, 10)],
        [fill("Greenland", RED, -0.1, 2.4, "carried", ease=0.3)],
        [{"kind": "number", "text": "2500 BC", "sub": "ALREADY HERE", "size_h": 0.05,
          "pos": [0.5, 0.16], "a": 0.3, "b": 2.4}])
    add("b06_already", "There were already people here, long before any ship.",
        [cl("There were already people here, long before any ship.", "already people")],
        [g(0.2, -55, 70, 22), g(1.2, -60, 72, 24)], [],
        [{"kind": "prop", "icon": "person_hoodie", "h": 0.12, "geo": [-52, 66], "a": 0.25, "b": 2.2}])
    add("b07_canada", "They had come across from what is now Canada.",
        [cl("They had come across from what is now Canada.", "from Canada")],
        [g(0.2, -70, 68, 28), g(1.2, -75, 66, 26)],
        [fill("Canada", "#C4B48A", 0.2, 2.2, "the near shore they crossed from", ease=0.45)],
        [{"kind": "route", "pts": [[-80, 62], [-64, 66], [-52, 68]], "head": True,
          "col": "#FFFFFF", "reveal": 0.8, "a": 0.2, "b": 2.2}])
    add("b08_north", "More of them walked north along the ice.",
        [cl("More of them walked north along the ice.", "walked north")],
        [g(0.2, -62, 74, 18), g(1.2, -55, 76, 16)], [],
        [{"kind": "prop", "icon": "person_hiker_a", "h": 0.1, "geo": [-50, 74], "a": 0.2, "b": 1.2},
         {"kind": "prop", "icon": "person_hiker_b", "h": 0.1, "geo": [-46, 76], "a": 0.7, "b": 2.2}])
    add("b09_985", "In 985 a sailing ship reached the southwest coast.",
        [cl("In 985 a sailing ship reached the southwest coast.", "in 985")],
        [g(0.2, -52, 62.2, 12), g(1.4, -49, 63.4, 10)],
        [fill("Greenland", RED, 0.05, 2.4, "the coast the ship reaches", ease=0.4)],
        [{"kind": "number", "text": "985", "sub": "A LANDING",
          "count": {"from": 900, "to": 985, "dur": 0.7, "fmt": "year"},
          "size_h": 0.07, "pos": [0.62, 0.18], "a": 0.15, "b": 2.4},
         ship("norse", GL_COAST, 0.25, 2.4, h=0.15, dur=2.0)])
    add("b10_snow", "On the snow they argued over what to call the place.",
        [cl("On the snow they argued over what to call the place.", "what to call it")],
        [cut(-48, 63, 8), g(1.6, -44, 66, 14)], [],
        [{"kind": "card", "face": "insert", "scene": "snow", "a": 0.05, "b": 4.8}])
    add("b11_snow2", "The name they picked was meant to bring more people.",
        [cl("The name they picked was meant to bring more people.", "bring more people")],
        [g(0.15, -48, 63, 8)], [], [])
    add("b12_sign", "New settlers came, and a sign named the island.",
        [cl("New settlers came, and a sign named the island.", "a sign on the island")],
        [cut(-45, 68, 18)],
        [fill("Greenland", "#E6D7B0", 0.15, 6.0, "the island, pale, while settlers arrive", ease=0.45)],
        [{"kind": "label", "text": "Greenland", "region": "Greenland", "a": 0.4, "b": 2.4}])
    add("b13_settlers", "The new settlers spread along the southern shore.",
        [cl("The new settlers spread along the southern shore.", "new settlers")],
        [g(0.2, -46, 64, 14), g(1.2, -44, 62, 12)], [],
        [{"kind": "prop", "icon": "person_man", "h": 0.1, "geo": [-46, 61.5], "a": 0.2, "b": 2.2}])
    add("b14_norse", "Norse settlements took the south, and a worry set in.",
        [cl("Norse settlements took the south, and a worry set in.", "Norse settlements")],
        [g(0.2, -45, 62, 12), g(1.3, -43, 61.5, 10)], [],
        [{"kind": "prop", "icon": "barrel_wood", "h": 0.08, "geo": [-45.5, 60.8], "a": 0.2, "b": 1.2},
         {"kind": "prop", "icon": "barrel_wood_b", "h": 0.08, "geo": [-44.2, 61.2], "a": 0.6, "b": 2.4}])
    add("b15_1261", "In 1261 the island was written into Norway.",
        [cl("In 1261 the island was written into Norway.", "in 1261")],
        [g(0.2, -15, 66, 32), g(1.5, -8, 65, 28)],
        [fill("Norway", BLUE, 0.2, 6.0, "Norway, the crown of 1261", ease=0.6),
         fill("Iceland", BLUE, 0.35, 3.0, "Iceland, in the same blue", ease=0.5),
         fill("Greenland", "#E6D7B0", 0.05, 2.8, "the island still pale beside the year", ease=0.3)],
        [{"kind": "number", "text": "1261", "sub": "WITH NORWAY", "bleed": True,
          "count": {"from": 1200, "to": 1261, "dur": 0.8, "fmt": "year"},
          "size_h": 0.22, "pos": [0.08, 0.32], "a": 0.2, "b": 2.8},
         {"kind": "label", "text": "Norway", "region": "Norway", "a": 0.5, "b": 2.8}])
    add("b16_spread", "By the late fourteenth century that blue had spread.",
        [cl("By the late fourteenth century that blue had spread.", "the blue had spread")],
        [g(0.2, -5, 64, 26), g(1.3, 2, 63, 22)],
        [fill("Norway", BLUE, -0.1, 2.4, "carried", ease=0.3)], [])
    add("b17_three", "Norway, Sweden and Denmark then shared one map.",
        [cl("Norway, Sweden and Denmark then shared one map.", "three kingdoms")],
        [cruise(15, 63, 16)],
        [fill("Norway", BLUE, 0.05, 9.0, "Norway in the union", ease=0.45),
         fill("Sweden", YELLOW, 0.2, 9.0, "Sweden beside it", ease=0.5),
         fill("Denmark", RED, 0.35, 9.0, "Denmark, the small red kingdom", ease=0.5)],
        [{"kind": "label", "text": "Norway", "region": "Norway", "a": 0.3, "b": 3.0},
         {"kind": "label", "text": "Sweden", "region": "Sweden", "a": 0.45, "b": 3.0},
         {"kind": "label", "text": "Denmark", "region": "Denmark", "a": 0.6, "b": 3.0}])
    add("b18_crown", "One crown sat on Denmark, the small partner that led.",
        [cl("One crown sat on Denmark, the small partner that led.", "one crown")],
        [g(0.2, 12, 60, 14), g(1.6, 11, 58, 12)], [],
        [{"kind": "hex_badge", "icon": "crown", "size_w": 0.12, "col": [230, 190, 70],
          "geo": [10.5, 56.0], "a": 0.3, "b": 5.8}])
    add("b19_crown2", "A second crown marked the dominant partner in the union.",
        [cl("A second crown marked the dominant partner in the union.", "the dominant partner")],
        [g(0.2, 13, 62, 15), g(1.2, 14, 61, 14)], [],
        [{"kind": "hex_badge", "icon": "crown", "size_w": 0.1, "col": [210, 170, 60],
          "geo": [12.0, 58.5], "a": 0.25, "b": 2.2}])
    add("b20_title", "Then the Napoleonic wars tore the union open.",
        [cl("Then the Napoleonic wars tore the union open.", "Napoleonic wars")],
        [g(0.15, 14, 62, 16)], [],
        [{"kind": "card", "face": "title", "text": "NAPOLEONIC WARS", "sub": "1803 – 1815",
          "pos": [0.5, 0.4], "a": 0.15, "b": 2.2}])
    add("b21_break", "The colours cracked, and a small ship slipped the border.",
        [cl("The colours cracked, and a small ship slipped the border.", "the colours cracked")],
        [g(0.2, 12, 60, 14), g(1.6, 10, 58, 13)],
        [fill("Denmark", RED, 0.2, 3.0, "Denmark holds its red through the break",
              **{"from": PINK, "transfer": {"dur": 1.0, "dir": "south"}})],
        [ship("break", [[8, 57], [6, 56], [4, 55.2]], 0.4, 3.0, h=0.1, dur=2.2)])
    add("b22_break2", "Two crowns remained, and the old union did not.",
        [cl("Two crowns remained, and the old union did not.", "two crowns remained")],
        [g(0.2, 12, 61, 15), g(1.3, 13, 60, 14)], [],
        [{"kind": "hex_badge", "icon": "crown", "size_w": 0.1, "col": [220, 180, 60],
          "geo": [11, 57.5], "a": 0.2, "b": 2.6},
         {"kind": "hex_badge", "icon": "crown", "size_w": 0.09, "col": [180, 150, 50],
          "geo": [15, 60], "a": 0.55, "b": 2.6}])
    add("b23_kept", "When it split, Denmark kept Greenland.",
        [cl("When it split, Denmark kept Greenland.", "kept Greenland")],
        [cruise(-42, 72, 18)],
        [fill("Greenland", RED, 0.2, 2.4, "the island stays with Denmark",
              **{"from": "#E6D7B0", "transfer": {"dur": 1.0, "dir": "radial"}})],
        [{"kind": "label", "text": "Greenland", "region": "Greenland", "a": 0.6, "b": 2.4}])
    add("b24_1944", "Iceland took independence in 1944, out of the same crown.",
        [cl("Iceland took independence in 1944, out of the same crown.", "1944 independent")],
        [g(0.2, -22, 64, 16), g(1.3, -20, 64.5, 12)],
        [fill("Iceland", BLUE, 0.15, 4.8, "Iceland, leaving the crown", ease=0.5)],
        [{"kind": "number", "text": "1944", "sub": "INDEPENDENT",
          "count": {"from": 1900, "to": 1944, "dur": 0.7, "fmt": "year"},
          "size_h": 0.07, "pos": [0.55, 0.18], "a": 0.2, "b": 2.4},
         {"kind": "flag_card", "flag": "IS", "size_w": 0.22, "geo": [-18.5, 64.8], "a": 0.35, "b": 2.4},
         {"kind": "label", "text": "Iceland", "region": "Iceland", "a": 0.5, "b": 2.4}])
    add("b25_faroe", "The Faroe Islands stayed, a small note beside Iceland.",
        [cl("The Faroe Islands stayed, a small note beside Iceland.", "the Faroe Islands")],
        [g(0.2, -12, 63, 10), g(1.2, -8, 62.5, 8)],
        [fill("Faroe Islands", RED, 0.2, 2.2, "the Faroes, still with Denmark", ease=0.45)],
        [{"kind": "flag_card", "flag": "FO", "size_w": 0.18, "geo": [-6.8, 62.0], "a": 0.3, "b": 2.2},
         {"kind": "label", "text": "Faroe Islands", "region": "Faroe Islands", "a": 0.45, "b": 2.2}])
    add("b26_2009", "Greenland's own self-rule arrived only in 2009.",
        [cl("Greenland's own self-rule arrived only in 2009.", "self-rule in 2009")],
        [cruise(-42, 73, 16)],
        [fill("Greenland", RED, 0.05, 2.4, "the island, under its own rule", ease=0.4)],
        [{"kind": "number", "text": "2009", "sub": "SELF-RULE",
          "count": {"from": 1944, "to": 2009, "dur": 0.8, "fmt": "year"},
          "size_h": 0.08, "pos": [0.5, 0.18], "a": 0.2, "b": 2.4}])
    add("b27_face", "The island tightens in the frame, still unmistakably red.",
        [cl("The island tightens in the frame, still unmistakably red.", "still red")],
        [g(0.2, -42, 73, 14), g(1.2, -40, 74, 12)], [],
        [{"kind": "label", "text": "Greenland", "region": "Greenland", "a": 0.3, "b": 2.2}])
    add("b28_left", "Everyone else had left the story. The island had not.",
        [cl("Everyone else had left the story. The island had not.", "everyone else left")],
        [g(0.2, -38, 72, 18), g(1.2, -34, 70, 22)], [], [])
    add("b29_wide", "It still looms over Europe, and over that little kingdom.",
        [cl("It still looms over Europe, and over that little kingdom.", "over the little kingdom")],
        [g(0.3, -22, 46, 68), g(1.5, -18, 42, 64)],
        [fill("Denmark", PINK, 0.2, 2.4, "the kingdom, small again, at the edge", ease=0.45)],
        [{"kind": "compare", "src": "Greenland", "onto": NORTH, "col": RED, "fit": 0.42,
          "detach": 0.1, "slide": 0.9, "a": 0.15, "b": 2.4},
         {"kind": "label", "text": "Denmark", "region": "Denmark", "a": 0.5, "b": 2.3}])
    return _wrap("greenland_denmark_remake", "Why the Danish crown holds Greenland", "80s",
                 beats, ["Greenland", "Denmark", "Norway", "Sweden", "Iceland", "Faroe Islands", "Canada"],
                 {"land": [168, 158, 132], "sea": [46, 110, 128]}, 1.7,
                 {"duration": 80.78, "hard_cuts": 8, "zoom_range_x": 16,
                  "wpm_windows": [[i, 200] for i in range(0, 81, 10)],
                  "note": "Windows match SHOTS.md / ref_oTTBp0g4eXw.mp4."},
                 ["Greenland joined Norway in 1261",
                  "Kalmar Union, then the Napoleonic break: Denmark kept Greenland",
                  "Iceland independent 1944; Greenland self-rule 2009"])


def _wrap(i, title, fmt, beats, subjects, grade, xs, ref, sources):
    return {
        "id": i, "title": title, "format": fmt, "cam_range": "authored",
        "prop_density": 0, "projection": {"xs": xs}, "grade": grade,
        "cam_policy": POLICY, "subjects": subjects, "ref_stats": ref,
        "sources": sources, "basemap": {"plates": ["world_z4", "hispaniola", "hispaniola_s2"]},
        "autodirect": {"props": False, "cover": False, "gaps": False},
        "beats": beats,
    }
