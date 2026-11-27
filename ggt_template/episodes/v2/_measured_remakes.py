"""Shot lists measured from the reference files (2 s contact + transcript).

Times are the reference clock. Narration is paraphrased. Cutaways are original
full-frame pictures, not frames lifted from the Shorts.
"""
from __future__ import annotations

RED = "#D4272C"
BLUE = "#2F6FE0"
GOLD = [245, 206, 40]


def F(region, col, a, b, why, alpha=0.78):
    return {"region": region, "col": col, "a": a, "b": b, "alpha": alpha, "why": why}


def P(icon, geo, a, b, **kw):
    d = {"kind": "prop", "icon": icon, "geo": geo, "h": kw.pop("h", 0.12), "a": a, "b": b}
    d.update(kw)
    return d


def cut(src, a, b):
    return {"kind": "inset", "src": src, "frame": "full", "size": 1.0,
            "pos": [0.5, 0.5], "a": a, "b": b}


def flag(name, geo, a, b, w=0.08):
    return {"kind": "flag_card", "flag": name, "size_w": w, "geo": geo, "a": a, "b": b}


def march(pts, a, b, col, **kw):
    d = {"kind": "route", "pts": pts, "a": a, "b": b, "col": col, "w": 0.0035,
         "fine": True, "head": True, "reveal": kw.pop("reveal", 1.4), "dash": [5, 9]}
    d.update(kw)
    return d


def beat(i, t0, t1, say, moves, overlays, fills=None, state="sat", role="turn"):
    # two clauses, captions already <= 6 words
    a, b = say
    return {"id": i, "role": role, "t0": t0, "t1": t1,
            "clauses": [(a[0], a[1]), (b[0], b[1])],
            "moves": moves, "overlays": overlays, "fills": fills or [], "state": state}


def hyw_measured():
    UK, FR = "United Kingdom", "France"
    both = lambda a, b: [F(FR, BLUE, a, b, "France in this beat"),
                         F(UK, RED, a, b, "England in this beat")]
    beats = [
        beat("h01", 0.06, 3.9, (
            ("Two countries, and neither would yield.", "two countries"),
            ("The fight sat on this narrow sea.", "on this narrow sea")),
            [[0.0, 2.0, 49.0, 26.0], [2.2, 1.2, 49.2, 22.0, "glide"]],
            [P("knight_map", [-1.2, 51.6], 1.4, 3.7, h=0.16),
             P("knight_map", [1.6, 49.6], 1.8, 3.7, h=0.16),
             P("cog_ship", [0.4, 50.5], 1.2, 3.7, h=0.08, sea=True)],
            role="hook"),
        beat("h02", 4.05, 8.3, (
            ("Forty-seven years, and still no end.", "forty-seven years"),
            ("It ran on to one hundred and sixteen.", "one hundred sixteen")),
            [[0.0, 1.2, 49.2, 16.0], [2.4, 0.6, 49.6, 14.0, "glide"]],
            [{"kind": "number", "text": "47", "sub": "YEARS", "count": [0, 47], "dur": 1.1,
              "size_h": 0.09, "col": GOLD, "pos": [0.5, 0.28], "a": 0.1, "b": 2.0},
             {"kind": "number", "text": "116", "sub": "YEARS", "count": [47, 116], "dur": 1.2,
              "size_h": 0.12, "col": GOLD, "pos": [0.5, 0.28], "a": 2.1, "b": 4.1},
             flag("gb", [-1.5, 52.4], 0.3, 4.1, 0.1),
             flag("fr", [2.2, 47.2], 0.5, 4.1, 0.1),
             P("knight_map", [-0.8, 51.3], 0.4, 4.1, h=0.2)],
            both(0.1, 4.2)),
        beat("h03", 8.45, 13.7, (
            ("No one stopped it until she appeared.", "until she appeared"),
            ("A knight's banner stood over England.", "a banner over England")),
            [[0.0, -1.0, 52.2, 9.0, "glide"], [2.6, -1.4, 52.6, 7.2, "glide"]],
            [P("knight_map", [-1.5, 52.8], 0.3, 5.0, h=0.32, pid="banner"),
             flag("gb", [-2.4, 53.2], 0.6, 5.0, 0.12),
             {"kind": "label", "text": "England", "geo": [-0.4, 51.6], "a": 0.4, "b": 5.0}],
            [F(UK, RED, 0.1, 5.1, "the banner stands on England")]),
        beat("h04", 13.85, 17.6, (
            ("The year was thirteen thirty-seven.", "thirteen thirty-seven"),
            ("The claim was written on old paper.", "written on old paper")),
            [[0.0, 0.2, 51.0, 14.0, "hard"], [2.0, -0.4, 51.4, 12.0, "glide"]],
            [{"kind": "number", "text": "1337", "size_h": 0.16, "pos": [0.5, 0.32], "a": 0.15, "b": 3.6},
             {"kind": "label", "text": "England", "geo": [-1.6, 52.6], "a": 1.2, "b": 3.6}],
            [F(UK, RED, 0.4, 3.6, "England on the paper map", 0.55)],
            state="parchment"),
        beat("h05", 17.75, 21.7, (
            ("The English king wanted a second crown.", "the English king"),
            ("France did not agree to that.", "France did not agree")),
            # Both kingdoms in one frame: England in the upper half, France below.
            [[0.0, 1.2, 49.6, 22.0], [2.4, 1.6, 49.3, 21.0, "glide"]],
            [P("king_map", [-1.6, 52.5], 0.2, 3.8, h=0.26, pid="king"),
             P("crown_blue", [2.3, 47.6], 0.35, 3.8, h=0.24, pid="france-crown"),
             {"kind": "label", "text": "England", "geo": [-3.2, 53.4], "a": 0.3, "b": 3.8},
             {"kind": "label", "text": "France", "geo": [3.6, 46.2], "a": 0.5, "b": 3.8}],
            [F(UK, RED, 0.05, 3.8, "his kingdom", 0.72),
             F(FR, BLUE, 0.05, 3.8, "the other crown", 0.72)],
            state="parchment"),
        beat("h06", 21.85, 25.7, (
            ("Knights in bright armour charged the field.", "knights charged the field"),
            ("They thought the day was already won.", "the day was won")),
            [[0.0, 1.8, 50.2, 6.0, "hard"], [2.0, 1.9, 50.15, 5.4, "glide"]],
            [cut("period/diorama_charge.jpg", 0.05, 3.7)]),
        beat("h07", 25.85, 29.6, (
            ("Then the English longbow answered them.", "the English longbow"),
            ("The charge broke before it arrived.", "the charge broke")),
            [[0.0, 1.9, 50.15, 5.4], [2.0, 1.85, 50.2, 5.6, "glide"]],
            [cut("period/diorama_bows.jpg", 0.05, 3.6)]),
        beat("h08", 29.75, 33.5, (
            ("Decades passed and the war changed hands.", "decades of war"),
            ("Crosses marked the ground England held.", "crosses on the ground")),
            [[0.0, 0.4, 49.4, 14.0, "hard"], [2.2, 1.0, 49.0, 13.0, "glide"]],
            [flag("england", [-1.6, 52.6], 0.3, 3.6, 0.09),
             flag("england", [-2.2, 51.2], 0.6, 3.6, 0.08),
             flag("fr", [2.3, 47.6], 0.8, 3.6, 0.09),
             P("knight_medieval", [0.2, 50.6], 0.4, 3.6, h=0.1)],
            both(0.1, 3.6)),
        beat("h09", 33.65, 39.2, (
            ("France fell into a mess of its own.", "fell into a mess"),
            ("Half the nobles were fighting each other.", "half the nobility")),
            [[0.0, 2.0, 47.8, 20.0, "hard"], [2.8, 2.4, 47.4, 18.5, "glide"]],
            [{"kind": "game_ui", "a": 0.05, "b": 5.4,
              "title": "DISPATCH",
              "resources": [["gold", "750"], ["grain", "3.1k"], ["wood", "751"], ["stone", "282"]],
              "log": [["England", "Push while they argue."],
                      ["France", "No truce. Not from us."],
                      ["England", "Then we keep the north."]],
              "notes": ["A city besieged", "Treasury is thin", "Nobles at war"],
              "tabs": ["Talk", "Army", "Coin", "Faith"]},
             flag("england", [1.6, 49.4], 0.4, 5.2, 0.07),
             flag("england", [2.4, 48.6], 0.7, 5.2, 0.07),
             flag("fr", [1.8, 47.2], 0.9, 5.2, 0.07)],
            [F(FR, "#8C3030", 0.2, 5.4, "the kingdom turning on itself", 0.45),
             F(UK, RED, 0.2, 5.4, "still in the fight", 0.4)],
            state="dark"),
        beat("h10", 39.35, 43.2, (
            ("Then she appeared, a girl from Domremy.", "a girl from Domremy"),
            ("No title, and no army of her own.", "no title, no army")),
            [[0.0, 5.4, 48.5, 8.0, "hard"], [2.2, 5.6, 48.4, 6.5, "glide"]],
            [P("joan_map", [5.67, 48.44], 0.3, 3.7, h=0.24, pid="joan"),
             {"kind": "label", "text": "Domremy", "geo": [5.2, 48.7], "a": 0.5, "b": 3.7},
             {"kind": "label", "text": "Joan", "geo": [6.05, 48.2], "a": 0.8, "b": 3.7}],
            [F(FR, BLUE, 0.15, 3.7, "her country", 0.4)]),
        beat("h11", 43.35, 47.2, (
            ("Joan of Arc. That was the name.", "Joan of Arc"),
            ("Just confidence, and a bold claim.", "just a bold claim")),
            [[0.0, 5.5, 48.4, 5.0], [2.0, 5.55, 48.42, 4.6, "glide"]],
            [cut("period/diorama_village.jpg", 0.08, 3.7),
             {"kind": "chip", "text": "JOAN", "pos": [0.5, 0.16], "a": 0.3, "b": 3.6}]),
        beat("h12", 47.35, 51.1, (
            ("They gave her armour and a horse.", "armour and a horse"),
            ("A banner went up over the column.", "a banner went up")),
            [[0.0, 3.5, 48.2, 8.0, "hard"], [2.0, 2.8, 48.1, 7.0, "glide"]],
            [cut("period/diorama_village.jpg", 0.05, 1.5),
             P("joan_mounted", [3.2, 48.2], 1.6, 3.6, h=0.2, pid="joan")]),
        beat("h13", 51.25, 55.1, (
            ("Soldiers who had quit came back.", "soldiers came back"),
            ("She rode for the siege at Orleans.", "the siege at Orleans")),
            [[0.0, 3.0, 48.2, 8.0], [2.2, 2.2, 48.0, 7.0, "glide"]],
            [march([[5.4, 48.4], [3.6, 48.2], [1.95, 47.9]], 0.15, 3.7, GOLD, reveal=2.2),
             P("joan_mounted", [5.4, 48.4], 0.2, 3.7, h=0.16, pid="joan",
               track={"pts": [[5.4, 48.4], [3.6, 48.2], [2.1, 47.95]], "dur": 3.0})],
            [F(FR, BLUE, 0.1, 3.7, "the ride west", 0.42),
             F(UK, RED, 0.1, 3.7, "the siege", 0.35)]),
        beat("h14", 55.25, 59.2, (
            ("She was wounded and went back out.", "wounded, then returned"),
            ("Orleans opened in fourteen twenty-nine.", "Orleans, 1429")),
            [[0.0, 1.9, 47.9, 6.5, "glide"], [2.2, 1.7, 47.85, 5.8, "glide"]],
            [{"kind": "chip", "text": "1429", "pos": [0.5, 0.18], "a": 1.6, "b": 3.8},
             {"kind": "label", "text": "Orleans", "geo": [2.3, 48.15], "a": 0.3, "b": 3.8},
             P("joan_mounted", [1.95, 47.9], 0.3, 3.8, h=0.18, pid="joan"),
             {"kind": "pulse", "geo": [1.9, 47.9], "a": 0.4, "b": 2.2, "r": 0.1, "col": [255, 255, 255]}],
            [F(FR, BLUE, 0.1, 3.8, "the city", 0.35)]),
        beat("h15", 59.35, 64.6, (
            ("The Loire towns lit up behind her.", "the Loire towns"),
            ("One fortress, then the next.", "one, then the next")),
            [[0.0, 2.4, 48.2, 7.5], [2.6, 3.2, 48.6, 7.0, "glide"]],
            [{"kind": "route", "pts": [[1.91, 47.9], [2.6, 48.3], [3.4, 48.8], [4.03, 49.26]],
              "a": 0.15, "b": 5.0, "col": GOLD, "reveal": 2.4, "flow": True, "ends": True, "head": True,
              "stations": [{"geo": [1.91, 47.9], "name": "Orleans"},
                           {"geo": [2.8, 48.5], "name": "Loire"},
                           {"geo": [4.03, 49.26], "name": "Reims"}]},
             P("joan_mounted", [1.91, 47.9], 0.2, 5.0, h=0.16, pid="joan",
               track={"pts": [[1.91, 47.9], [2.8, 48.5], [4.0, 49.2]], "dur": 4.0})],
            [F(FR, BLUE, 0.1, 5.1, "the campaign", 0.4),
             F(UK, RED, 0.1, 5.1, "what she rode through", 0.32)]),
        beat("h16", 64.75, 68.6, (
            ("Charles was crowned, and hope came back.", "hope came back"),
            ("The English wanted her off the map.", "off the map")),
            [[0.0, 3.2, 49.0, 8.0], [2.2, 2.6, 49.2, 7.2, "glide"]],
            [P("king_map", [2.2, 49.4], 0.3, 3.7, h=0.22),
             P("joan_mounted", [3.4, 49.1], 0.4, 3.7, h=0.15, pid="joan"),
             {"kind": "label", "text": "Reims", "geo": [4.1, 49.3], "a": 0.5, "b": 3.7}],
            [F(FR, BLUE, 0.1, 3.7, "the coronation", 0.45)]),
        beat("h17", 68.75, 72.6, (
            ("They took her on the road to Rouen.", "the road to Rouen"),
            ("A church court was already waiting.", "a court was waiting")),
            [[0.0, 1.6, 49.4, 6.0, "glide"], [2.2, 1.15, 49.44, 4.8, "glide"]],
            [march([[2.8, 49.4], [2.0, 49.42], [1.1, 49.44]], 0.15, 3.7, RED, reveal=1.6),
             P("joan_mounted", [2.8, 49.4], 0.2, 3.2, h=0.14, pid="joan",
               track={"pts": [[2.8, 49.4], [1.8, 49.42], [1.15, 49.44]], "dur": 2.6}),
             {"kind": "label", "text": "Rouen", "geo": [0.7, 49.6], "a": 1.4, "b": 3.7}],
            [F(FR, BLUE, 0.1, 3.7, "the road", 0.3)]),
        beat("h18", 72.75, 78.4, (
            ("They accused her and they sentenced her.", "they sentenced her"),
            ("The square in Rouen held the stake.", "the stake in Rouen")),
            [[0.0, 1.1, 49.44, 4.0, "hard"], [2.6, 1.12, 49.42, 3.6, "glide"]],
            [cut("period/diorama_stake.jpg", 0.1, 5.4)]),
        beat("h19", 78.55, 84.2, (
            ("The fire did not put France back.", "the fire did not"),
            ("She became the sign they marched under.", "the sign they marched under")),
            [[0.0, 1.2, 48.8, 14.0, "hard"], [2.8, 1.4, 48.4, 15.0, "glide"]],
            [flag("fr", [2.4, 47.4], 0.4, 5.4, 0.1),
             flag("england", [-1.6, 52.5], 0.6, 5.4, 0.09),
             P("joan_mounted", [2.0, 48.6], 0.8, 5.4, h=0.12)],
            [F(FR, BLUE, 0.2, 5.5, "what remained", 0.5)]),
        beat("h20", 84.35, 90.2, (
            ("French columns walked the garrisons home.", "walked the garrisons home"),
            ("England's flags came off the inland towns.", "flags came off")),
            [[0.0, 1.0, 48.6, 14.0], [3.0, 1.6, 49.2, 13.0, "glide"]],
            [flag("fr", [1.5, 47.8], 0.3, 5.6, 0.08),
             flag("fr", [3.2, 48.8], 0.7, 5.6, 0.08),
             flag("fr", [0.2, 46.4], 1.1, 5.6, 0.08),
             flag("england", [-1.8, 52.4], 0.4, 5.6, 0.08),
             march([[0.3, 46.5], [1.4, 48.4], [1.85, 50.8]], 0.2, 5.6, BLUE, reveal=2.4)],
            both(0.1, 5.7)),
        beat("h21", 90.35, 97.2, (
            ("The Hundred Years' War, thirteen thirty-seven.", "the Hundred Years' War"),
            ("To fourteen fifty-three. France held.", "to fourteen fifty-three")),
            [[0.0, 1.2, 48.2, 18.0, "glide"], [3.4, 0.6, 48.8, 20.0, "glide"]],
            [{"kind": "display", "text": "Hundred Years' War", "size_h": 0.055,
              "pos": [0.5, 0.22], "a": 0.2, "b": 6.6},
             {"kind": "chip", "text": "1337–1453", "pos": [0.5, 0.30], "a": 0.6, "b": 6.6},
             flag("fr", [2.2, 47.2], 0.8, 6.6, 0.09),
             flag("england", [-1.5, 52.6], 1.0, 6.6, 0.09)],
            both(0.15, 6.7), role="payoff"),
    ]
    return {
        "slug": "hyw_remake", "id": "hyw_remake",
        "title": "France and England, the long war (remake of -VWk5IDn3CA)",
        "subjects": [FR, UK], "zoom": 14.0,
        "plates": ["uk_close", "uk_mid", "uk_wide", "eu_wide", "world_z4"],
        "projection": {"xs": 1.15},
        "grade": {"land": [118, 124, 86], "sea": [28, 84, 108]},
        "note": "Timed to ref_-VWk5IDn3CA (97.5 s). Parchment at 14 s, charge cutaway at 22 s, longbow at 26 s, Joan at 40 s, stake at 73 s, title at 90 s.",
        "sources": [
            "Reference clock measured from ref_-VWk5IDn3CA (2 s contact).",
            "Sumption, The Hundred Years War: 1337, Crecy, Orleans 1429, Reims, Rouen 1431, 1453.",
        ],
        "marks": [[1, "hook"], [6, "116 years"], [11, "banner"], [15, "parchment"],
                  [19, "king"], [24, "charge"], [28, "longbow"], [36, "chaos"],
                  [41, "Domremy"], [49, "horse"], [57, "Orleans"], [62, "Loire"],
                  [75, "stake"], [93, "title"]],
        "beats": beats,
    }


def canada_measured():
    CA, US = "Canada", "United States of America"
    both = lambda a, b, ac=0.72: [F(CA, RED, a, b, "Canada in this beat", ac),
                                  F(US, BLUE, a, b, "the United States in this beat", ac)]
    beats = [
        beat("c01", 0.06, 3.8, (
            ("The United States once tried to take it.", "once tried to take it"),
            ("Canada was the country next door.", "the country next door")),
            [[0.0, -100.0, 46.0, 52.0], [2.2, -98.0, 45.0, 48.0, "glide"]],
            [{"kind": "label", "text": "USA", "geo": [-98.0, 39.0], "a": 0.3, "b": 3.6, "fs": 1.4},
             {"kind": "label", "text": "CANADA", "geo": [-100.0, 54.0], "a": 0.5, "b": 3.6, "fs": 1.2}],
            [F("United States of America", BLUE, 0.2, 3.6, "the country named on the opener", 0.72)],
            role="hook"),
        beat("c02", 3.95, 7.7, (
            ("Today they share a quiet land border.", "a quiet land border"),
            ("It is one of the longest on the map.", "one of the longest")),
            [[0.0, -98.0, 45.0, 48.0], [2.2, -96.0, 46.0, 46.0, "glide"]],
            [{"kind": "label", "text": "CANADA", "geo": [-96.0, 58.0], "a": 0.2, "b": 3.6, "fs": 1.5},
             {"kind": "label", "text": "USA", "geo": [-98.0, 40.0], "a": 0.3, "b": 3.6, "fs": 1.4}],
            both(0.15, 3.7, 0.8)),
        beat("c03", 7.85, 11.5, (
            ("Well. Mostly quiet.", "mostly quiet"),
            ("It was not always like that.", "not always like that")),
            [[0.0, -96.0, 46.0, 46.0], [2.0, -94.0, 47.0, 44.0, "glide"]],
            [{"kind": "label", "text": "CANADA", "geo": [-95.0, 56.0], "a": 0.2, "b": 3.5, "fs": 1.3},
             {"kind": "label", "text": "USA", "geo": [-97.0, 39.0], "a": 0.2, "b": 3.5, "fs": 1.2}],
            both(0.1, 3.6, 0.75)),
        beat("c04", 11.65, 15.5, (
            ("Back in seventeen seventy-five.", "seventeen seventy-five"),
            ("The colonies looked north.", "looked north")),
            [[0.0, -78.0, 44.0, 18.0, "hard"], [2.2, -75.0, 45.0, 16.0, "glide"]],
            [{"kind": "number", "text": "1775", "size_h": 0.14, "pos": [0.5, 0.30], "a": 0.15, "b": 3.7},
             {"kind": "label", "text": "Britain", "geo": [-72.0, 47.5], "a": 1.2, "b": 3.7}],
            [F(CA, "#C4A574", 0.8, 3.7, "the paper map of the north", 0.45)],
            state="parchment"),
        beat("c05", 15.65, 19.5, (
            ("What if British Canada just joined.", "what if Canada joined"),
            ("A flag went up over the colony.", "a flag over the colony")),
            [[0.0, -72.0, 47.0, 12.0], [2.2, -71.5, 47.2, 10.0, "glide"]],
            [flag("red_ensign", [-73.5, 46.8], 0.4, 3.7, 0.16),
             {"kind": "label", "text": "Canada", "geo": [-70.5, 48.5], "a": 0.3, "b": 3.7}],
            [F(CA, RED, 0.15, 3.7, "the colony", 0.55),
             F(US, BLUE, 0.15, 3.7, "the colonies", 0.5)],
            state="parchment"),
        beat("c06", 19.65, 23.4, (
            ("Take Montreal and Quebec City.", "Montreal and Quebec"),
            ("And hope the locals would help.", "hope the locals help")),
            [[0.0, -72.5, 46.2, 8.0, "hard"], [2.0, -72.2, 46.4, 7.2, "glide"]],
            [{"kind": "label", "text": "MONTREAL", "geo": [-73.6, 45.5], "a": 0.2, "b": 3.6},
             {"kind": "label", "text": "QUEBEC", "geo": [-71.2, 46.8], "a": 0.5, "b": 3.6},
             {"kind": "pulse", "geo": [-73.6, 45.5], "a": 0.8, "b": 3.4, "r": 0.06, "col": GOLD, "n": 2},
             {"kind": "pulse", "geo": [-71.2, 46.8], "a": 1.2, "b": 3.4, "r": 0.06, "col": GOLD, "n": 2}],
            [F(CA, RED, 0.1, 3.6, "the two cities", 0.55),
             F(US, BLUE, 0.1, 3.6, "the start line", 0.45)]),
        beat("c07", 23.55, 27.3, (
            ("Turn Quebec into a fourteenth colony.", "a fourteenth colony"),
            ("At first, the march actually worked.", "at first it worked")),
            [[0.0, -74.0, 45.2, 10.0], [2.0, -73.6, 45.4, 8.5, "glide"]],
            [{"kind": "display", "text": "14th colony", "size_h": 0.06, "pos": [0.5, 0.24], "a": 0.2, "b": 3.6},
             march([[-73.4, 44.4], [-73.55, 45.1], [-73.57, 45.5]], 0.8, 3.6, [80, 140, 255])],
            [F(CA, RED, 0.1, 3.6, "the target", 0.5),
             F(US, BLUE, 0.1, 3.6, "the column", 0.45)]),
        beat("c08", 27.45, 31.3, (
            ("One army quickly took Montreal.", "quickly took Montreal"),
            ("Blue dots walked up the river.", "dots up the river")),
            [[0.0, -73.5, 45.3, 6.5], [2.2, -73.4, 45.6, 5.8, "glide"]],
            [march([[-73.45, 44.5], [-73.55, 45.05], [-73.57, 45.5]], 0.15, 3.7, [70, 130, 255], reveal=1.6),
             {"kind": "label", "text": "MONTREAL", "geo": [-74.0, 45.7], "a": 0.4, "b": 3.7},
             flag("us", [-73.7, 45.3], 1.4, 3.7, 0.1)],
            [F(CA, RED, 0.1, 3.7, "the city taken", 0.5)]),
        beat("c09", 31.45, 35.4, (
            ("Another army marched through Maine.", "marched through Maine"),
            ("Toward Quebec, hungry and late.", "toward Quebec, hungry")),
            [[0.0, -71.6, 46.0, 7.0], [2.2, -71.3, 46.5, 6.2, "glide"]],
            [{"kind": "route", "pts": [[-69.8, 44.9], [-70.5, 45.7], [-71.0, 46.4], [-71.21, 46.81]],
              "a": 0.15, "b": 3.8, "col": [80, 150, 255], "fine": True, "head": True,
              "reveal": 2.0, "flow": True,
              "stations": [{"geo": [-69.8, 44.9], "name": "Maine"},
                           {"geo": [-70.6, 45.8], "name": "Woods"},
                           {"geo": [-71.21, 46.81], "name": "Quebec"}]},
             {"kind": "label", "text": "QUEBEC CITY", "geo": [-70.6, 47.15], "a": 1.6, "b": 3.8}],
            [F(CA, RED, 0.1, 3.8, "Quebec", 0.5),
             F(US, BLUE, 0.1, 3.8, "the woods", 0.4)]),
        beat("c10", 35.55, 39.3, (
            ("Cold, hunger, disease.", "cold, hunger, disease"),
            ("They attacked anyway, and failed.", "they attacked and failed")),
            [[0.0, -71.3, 46.6, 6.0], [2.0, -71.4, 46.5, 6.4, "glide"]],
            [{"kind": "pulse", "geo": [-71.21, 46.81], "a": 0.3, "b": 3.5, "r": 0.08, "col": GOLD, "n": 3},
             {"kind": "pulse", "geo": [-70.8, 46.3], "a": 0.8, "b": 3.5, "r": 0.06, "col": GOLD, "n": 2},
             {"kind": "label", "text": "QUEBEC", "geo": [-71.21, 46.81], "a": 0.2, "b": 3.5}],
            [F(CA, RED, 0.1, 3.6, "the city that held", 0.62)]),
        beat("c11", 39.45, 43.0, (
            ("The column was forced to retreat.", "forced to retreat"),
            ("Canada stayed where it was.", "Canada stayed")),
            [[0.0, -72.2, 46.0, 8.0], [2.0, -73.2, 45.2, 8.5, "glide"]],
            [march([[-71.2, 46.7], [-72.2, 45.9], [-73.4, 45.0]], 0.15, 3.4, [70, 130, 255], reveal=1.5),
             {"kind": "label", "text": "MONTREAL", "geo": [-73.6, 45.5], "a": 1.2, "b": 3.4}],
            [F(CA, RED, 0.1, 3.4, "still Canada", 0.55)]),
        beat("c12", 43.15, 46.9, (
            ("Eighteen twelve. Britain was busy.", "eighteen twelve"),
            ("So the United States looked north again.", "looked north again")),
            [[0.0, -96.0, 48.0, 32.0, "hard"], [2.0, -92.0, 47.0, 30.0, "glide"]],
            [{"kind": "number", "text": "1812", "size_h": 0.16, "pos": [0.38, 0.32], "a": 0.1, "b": 3.6},
             flag("gb", [-4.0, 54.0], 1.2, 3.6, 0.08)],
            both(0.3, 3.6, 0.55), role="turn"),
        beat("c13", 47.05, 50.8, (
            ("This should be a walk in the park.", "a walk in the park"),
            ("The plan was three columns at once.", "three columns at once")),
            [[0.0, -85.0, 43.0, 16.0], [2.2, -80.0, 43.8, 14.0, "glide"]],
            [flag("us", [-87.0, 42.0], 0.3, 3.6, 0.14),
             {"kind": "label", "text": "USA", "geo": [-90.0, 40.0], "a": 0.4, "b": 3.6}],
            [F(US, BLUE, 0.1, 3.6, "the attacker", 0.6),
             F(CA, RED, 0.1, 3.6, "the country ahead", 0.55)]),
        beat("c14", 50.95, 54.8, (
            ("Through Detroit, Niagara, the St Lawrence.", "Detroit, Niagara, St Lawrence"),
            ("Three arrows stepped off together.", "three arrows stepped off")),
            [[0.0, -79.5, 43.8, 12.0], [2.2, -78.5, 44.0, 11.0, "glide"]],
            [march([[-83.2, 42.15], [-83.0, 42.35]], 0.15, 3.7, [70, 140, 255], reveal=0.9),
             march([[-79.05, 43.0], [-79.08, 43.25]], 0.4, 3.7, [70, 140, 255], reveal=0.9),
             march([[-76.0, 44.2], [-75.2, 44.7], [-74.6, 45.1]], 0.7, 3.7, [70, 140, 255], reveal=1.2),
             {"kind": "label", "text": "Detroit", "geo": [-83.4, 42.5], "a": 0.3, "b": 3.7, "fs": 0.8},
             {"kind": "label", "text": "Niagara", "geo": [-78.6, 43.3], "a": 0.6, "b": 3.7, "fs": 0.8},
             {"kind": "label", "text": "St Lawrence", "geo": [-75.6, 44.4], "a": 0.9, "b": 3.7, "fs": 0.75}],
            both(0.1, 3.8, 0.6)),
        beat("c15", 54.95, 58.7, (
            ("They ran into organised resistance.", "organised resistance"),
            ("Flags stood on the Canadian bank.", "flags on the bank")),
            [[0.0, -79.0, 44.2, 12.0], [2.2, -78.2, 44.4, 11.2, "glide"]],
            [flag("gb", [-79.4, 43.6], 0.3, 3.6, 0.08),
             flag("gb", [-81.5, 43.0], 0.5, 3.6, 0.08),
             flag("gb", [-76.5, 44.6], 0.7, 3.6, 0.08),
             flag("us", [-83.0, 42.2], 0.4, 3.6, 0.07),
             flag("us", [-79.0, 42.9], 0.6, 3.6, 0.07),
             flag("us", [-76.2, 44.0], 0.8, 3.6, 0.07)],
            both(0.1, 3.7, 0.62)),
        beat("c16", 58.85, 62.6, (
            ("After Napoleon, Britain sent more men.", "Britain sent more men"),
            ("The offensive changed sides.", "the offensive changed sides")),
            [[0.0, -70.0, 44.0, 22.0], [2.2, -74.0, 43.0, 18.0, "glide"]],
            [march([[-50.0, 48.0], [-60.0, 45.0], [-70.0, 43.5]], 0.2, 3.6, GOLD, reveal=1.8),
             P("cog_ship", [-55.0, 46.5], 0.3, 3.6, h=0.1, sea=True,
               track={"pts": [[-48.0, 47.5], [-58.0, 45.5], [-68.0, 43.8]], "dur": 2.8, "sea": True}),
             flag("gb", [-79.2, 43.5], 1.6, 3.6, 0.08)],
            both(0.2, 3.6, 0.5)),
        beat("c17", 62.75, 66.6, (
            ("And the result was Washington burning.", "Washington burning"),
            ("The president's house went with it.", "the house went too")),
            [[0.0, -77.04, 38.91, 6.0, "glide"], [2.2, -77.0, 38.88, 5.2, "glide"]],
            [P("whitehouse_simple", [-77.04, 38.91], 0.25, 3.6, h=0.14),
             {"kind": "blast", "look": "fire", "size": 0.16, "geo": [-77.04, 38.91], "a": 1.2, "b": 3.4},
             {"kind": "label", "text": "WASHINGTON", "geo": [-77.4, 39.15], "a": 0.3, "b": 3.6}],
            [F(US, "#8C3030", 0.15, 3.7, "the capital", 0.4)]),
        beat("c18", 66.75, 70.6, (
            ("Twenty-five years later, another try.", "twenty-five years later"),
            ("They called it the Patriot War.", "the Patriot War")),
            [[0.0, -82.0, 44.0, 14.0, "hard"], [2.2, -80.0, 44.2, 13.0, "glide"]],
            [{"kind": "display", "text": "Patriot War", "size_h": 0.06, "pos": [0.62, 0.28], "a": 0.4, "b": 3.7},
             {"kind": "chip", "text": "1838", "pos": [0.62, 0.36], "a": 0.8, "b": 3.7},
             flag("us", [-83.0, 42.4], 0.3, 3.7, 0.08),
             flag("gb", [-79.5, 43.5], 0.5, 3.7, 0.08)],
            both(0.1, 3.7, 0.55)),
        beat("c19", 70.75, 74.6, (
            ("Small bands showed up at the rivers.", "small bands showed up"),
            ("A few raids, and no real plan.", "a few raids")),
            [[0.0, -79.5, 43.4, 8.0], [2.2, -79.2, 43.3, 7.2, "glide"]],
            [flag("us", [-79.3, 42.95], 0.3, 3.7, 0.08),
             flag("fr", [-79.0, 43.15], 0.6, 3.7, 0.07),
             flag("gb", [-79.15, 43.45], 0.5, 3.7, 0.08),
             march([[-79.2, 43.0], [-79.1, 43.18]], 0.4, 2.4, [70, 140, 255], reveal=0.8)],
            both(0.1, 3.7, 0.55)),
        beat("c20", 74.75, 78.6, (
            ("No help from the government.", "no help from government"),
            ("No help from the people living there.", "no help from people")),
            [[0.0, -78.5, 43.6, 9.0], [2.2, -77.8, 43.8, 8.4, "glide"]],
            [P("whitehouse_simple", [-77.5, 43.2], 0.4, 3.6, h=0.12),
             flag("us", [-79.6, 42.8], 0.3, 3.6, 0.07),
             flag("gb", [-78.8, 43.6], 0.5, 3.6, 0.07)],
            both(0.1, 3.7, 0.5)),
        beat("c21", 78.75, 82.5, (
            ("The result was easy to guess.", "easy to guess"),
            ("The raids died at the same rivers.", "died at the rivers")),
            [[0.0, -79.0, 43.8, 10.0], [2.0, -80.0, 44.0, 11.0, "glide"]],
            [flag("gb", [-79.2, 43.5], 0.3, 3.6, 0.09),
             flag("us", [-82.5, 42.6], 0.5, 3.6, 0.08)],
            both(0.1, 3.6, 0.55)),
        beat("c22", 82.65, 86.5, (
            ("Even in the twentieth century.", "the twentieth century"),
            ("There was a plan to invade Canada.", "a plan to invade")),
            [[0.0, -98.0, 46.0, 48.0], [2.2, -96.0, 47.0, 46.0, "glide"]],
            [{"kind": "number", "text": "1930", "sub": "THE PLAN", "size_h": 0.14,
              "pos": [0.32, 0.42], "a": 0.2, "b": 3.7}],
            both(0.15, 3.7, 0.7)),
        beat("c23", 86.65, 90.5, (
            ("They called the paper War Plan Red.", "War Plan Red"),
            ("Stations and roads. No soldiers moved.", "no soldiers moved")),
            [[0.0, -80.0, 45.0, 16.0], [2.2, -78.0, 45.2, 14.5, "glide"]],
            [{"kind": "chip", "text": "RED", "pos": [0.5, 0.18], "a": 0.15, "b": 3.7},
             {"kind": "route", "pts": [[-76.2, 42.6], [-75.2, 43.8], [-74.0, 45.0], [-73.6, 45.5], [-71.2, 46.8]],
              "a": 0.2, "b": 3.7, "col": GOLD, "fine": True, "dash": [8, 8], "reveal": 2.0,
              "flow": True, "ends": True, "head": False,
              "stations": [{"geo": [-76.2, 42.6], "name": "Albany"},
                           {"geo": [-73.6, 45.5], "name": "Montreal"},
                           {"geo": [-71.2, 46.8], "name": "Quebec"}]}],
            both(0.1, 3.7, 0.35), state="blueprint"),
        beat("c24", 90.65, 94.4, (
            ("Then the world changed, far from here.", "the world changed"),
            ("An easel in Europe, and a different war.", "a different war")),
            [[0.0, 10.0, 50.0, 28.0, "hard"], [2.2, 8.0, 49.0, 24.0, "glide"]],
            [P("easel_chair", [10.5, 48.5], 0.6, 3.6, h=0.16),
             {"kind": "label", "text": "Europe", "geo": [6.0, 50.5], "a": 0.3, "b": 3.6}],
            [F("France", RED, 0.4, 3.6, "the continent that caught fire", 0.45),
             F("Germany", RED, 0.5, 3.6, "the same fire", 0.4)]),
        beat("c25", 94.55, 97.8, (
            ("Instead of enemies, they became allies.", "they became allies"),
            ("The border they drew stayed a border.", "the border stayed")),
            [[0.0, -100.0, 46.0, 50.0, "hard"], [1.8, -98.0, 46.0, 48.0, "glide"]],
            [{"kind": "label", "text": "ALLIES", "geo": [-98.0, 42.0], "a": 0.4, "b": 3.1, "fs": 1.2}],
            [F(CA, RED, 0.2, 3.1, "still Canada", 0.35),
             F(US, "#1A2744", 0.2, 3.1, "the ally", 0.55)],
            state="dark", role="payoff"),
    ]
    return {
        "slug": "canada_invasion_remake", "id": "canada_invasion_remake",
        "title": "How the invasion of Canada failed (remake of DOYcuJz1DJ4)",
        "subjects": [CA, US], "zoom": 16.0,
        "plates": ["na_east", "na_east_wide", "na_continent", "eu_wide", "world_z4"],
        "projection": {"xs": 1.55},
        "grade": {"land": [120, 118, 80], "sea": [24, 78, 108]},
        "note": "Timed to ref_DOYcuJz1DJ4 (98.1 s). 1775 parchment at 12 s, Montreal march at 28 s, 1812 at 43 s, three arrows at 51 s, Washington at 63 s, 1930 at 83 s.",
        "sources": [
            "Reference clock measured from ref_DOYcuJz1DJ4 (2 s contact).",
            "NPS, the 1775 and 1812 invasions; War Plan Red was never executed.",
        ],
        "marks": [[1, "hook"], [5, "names"], [13, "1775"], [17, "ensign"],
                  [29, "Montreal"], [33, "Quebec"], [43, "1812"], [52, "three arrows"],
                  [56, "flags"], [64, "Washington"], [72, "raids"], [84, "1930"],
                  [88, "plan red"], [96, "allies"]],
        "beats": beats,
    }
