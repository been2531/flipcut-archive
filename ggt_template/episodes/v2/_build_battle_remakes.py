#!/usr/bin/env python3
"""Author the two battle remakes and their silent master timelines.

Narration is paraphrased from the public transcripts of
-VWk5IDn3CA (Hundred Years' War, ~98 s) and DOYcuJz1DJ4 (Canada, ~98 s).
Shot times follow those chapters plus the shot-grammar stamps
(leader t=11, charge t=25, Joan t=51, flags t=96; archival t=12, flag cards t=17).

    python3 episodes/v2/_build_battle_remakes.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # ggt_template/
EP = ROOT / "episodes" / "v2"

RED = [206, 36, 44]
BLUE = [32, 86, 210]
GOLD = [245, 206, 64]
INK = [28, 32, 38]


def clause_pack(say, cap, t0, dur):
    words = say.split()
    step = dur / max(1, len(words))
    return {
        "say": say, "cap": cap, "t0": round(t0, 3), "t1": round(t0 + dur, 3),
        "words": [{"w": w.strip(".,;:\"'?!"),
                   "a": round(t0 + i * step, 3),
                   "b": round(t0 + (i + 1) * step, 3)} for i, w in enumerate(words)],
    }


def build(spec):
    """spec['beats'] entries carry clauses [(say, cap, dur)], cam moves, overlays, fills."""
    story_beats = []
    tl_beats = []
    t = 0.06
    for b in spec["beats"]:
        clauses = []
        extra = float(spec.get("extra") or 0)
        if "t0" in b and "t1" in b:
            t = float(b["t0"])
            t1_target = float(b["t1"])
            n = len(b["clauses"])
            gap = 0.06
            each = min(3.35, (t1_target - t - gap * (n - 1)) / max(1, n))
            cursor = t
            for item in b["clauses"]:
                say, cap = item[0], item[1]
                clauses.append(clause_pack(say, cap, cursor, each))
                cursor += each + gap
        else:
            cursor = t
            for say, cap, dur in b["clauses"]:
                dur = min(3.35, dur + extra)
                clauses.append(clause_pack(say, cap, cursor, dur))
                cursor += dur + 0.08
        t1 = clauses[-1]["t1"]
        # moves are seconds from the beat start
        story_beats.append({
            "id": b["id"], "role": b.get("role", "turn"),
            "t_hint": [round(t, 3), round(t1, 3)],
            "say": " ".join(c[0] for c in b["clauses"]),
            "clauses": [{"say": item[0], "cap": item[1]} for item in b["clauses"]],
            "cam": {"moves": b["moves"], "transition": b.get("transition", "glide")},
            "plate": {"state": b.get("state", "sat"), "fills": b.get("fills") or []},
            "overlays": b.get("overlays") or [],
        })
        tl_beats.append({
            "id": b["id"], "role": b.get("role", "turn"),
            "say": " ".join(c[0] for c in b["clauses"]),
            "t0": round(t, 3), "t1": round(t1, 3),
            "clauses": clauses,
        })
        t = t1 + 0.14
    total = round(tl_beats[-1]["t1"] + 0.2, 3)
    windows = []
    x = 0.0
    while x < total - 1:
        b = min(total, x + 10.0)
        words = 0
        for tb in tl_beats:
            for c in tb["clauses"]:
                for w in c["words"]:
                    if x <= w["a"] < b:
                        words += 1
        windows.append([round(x, 1), round(words / (b - x) * 60, 1)])
        x += 5.0
    story = {
        "id": spec["id"], "title": spec["title"], "format": "80s",
        "total_hint": total, "cam_range": "authored", "time_aligned": True,
        "autodirect": {"props": False, "cover": False},
        "prop_density": 1,
        "cam_policy": {"long_hold_s": 6.5, "sub_gap_s": 3.2, "sub_dist_h": 0.28,
                       "sub_max": 2, "burst_max": 1.25, "target_dv": 2.3, "target_zj": 1.1},
        "subjects": spec["subjects"],
        "ref_stats": {"duration": total, "zoom_range_x": spec["zoom"], "hard_cuts": 8,
                      "wpm_windows": windows, "time_aligned": True,
                      "note": spec["note"]},
        "audio_first": {"wpm_target": 172, "clause_max_s": 3.4,
                        "pause_s": [0.08, 0.14], "first_word_s": 0.06,
                        "mix": {"bed": None, "sfx": "entrance_only", "lufs": -14}},
        "grade": spec["grade"],
        "projection": spec.get("projection") or {"xs": 1.0},
        "basemap": {"src": "gibs", "plates": spec["plates"]},
        "sources": spec["sources"],
        "marks": spec["marks"],
        "beats": story_beats,
    }
    tl = {"total": total, "beats": tl_beats, "alignment": {"method": "authored-silent"},
          "wpm": 172, "spoken_wpm": 172, "first_word_s": 0.06}
    ep = EP / spec["slug"]
    (ep / "out").mkdir(parents=True, exist_ok=True)
    (ep / "story_v2.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))
    (ep / "out" / "master_timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print(f"{spec['slug']}: {len(story_beats)} beats, {total}s")
    return ep


def P(icon, geo, a, b, **kw):
    d = {"kind": "prop", "icon": icon, "geo": geo, "h": kw.pop("h", 0.09), "a": a, "b": b}
    d.update(kw)
    return d


def R(pts, a, b, col, **kw):
    d = {"kind": "route", "pts": pts, "a": a, "b": b, "col": col, "w": 0.007,
         "head": True, "reveal": kw.pop("reveal", 1.2)}
    d.update(kw)
    return d


def hyw():
    # Camera stays in a narrow band so bursts stay comparable, with hard cuts
    # into the two battle close-ups the reference uses (charge, Joan).
    WIDE = [1.0, 49.0, 11.5]
    beats = []

    def add(**kw):
        beats.append(kw)

    add(id="b01_hook", role="hook",
        clauses=[("Two crowns, and a war that refused to end.", "two crowns, one war", 2.6),
                 ("France and England both wanted the same throne.", "the same throne", 2.5)],
        moves=[[0.0, 0.6, 49.2, 12.4], [2.4, 1.1, 48.8, 11.2, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": 0.3, "b": 5.4, "alpha": 0.42,
                "why": "the two kingdoms the hook names"},
               {"region": "United Kingdom", "col": "#E24B4B", "a": 0.7, "b": 5.4, "alpha": 0.40,
                "why": "England, named in the line"}],
        overlays=[
            {"kind": "flag_card", "flag": "fr", "size_w": 0.16, "geo": [1.6, 48.6], "a": 0.2, "b": 5.2},
            {"kind": "flag_card", "flag": "gb", "size_w": 0.18, "geo": [-1.6, 52.6], "a": 0.55, "b": 5.2},
            {"kind": "label", "text": "France", "geo": [2.2, 46.8], "a": 0.4, "b": 5.2, "fs": 1.05},
            {"kind": "label", "text": "England", "geo": [-1.4, 52.4], "a": 0.8, "b": 5.2, "fs": 1.0},
        ])
    add(id="b02_years", role="setup",
        clauses=[("It dragged on for one hundred and sixteen years.", "one hundred sixteen years", 2.8),
                 ("No truce ever really stuck.", "no truce stuck", 2.2)],
        moves=[[0.0, 1.1, 48.8, 11.2], [2.2, 0.4, 49.4, 10.6, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": -0.2, "b": 5.2, "alpha": 0.42, "why": "carried"},
               {"region": "United Kingdom", "col": "#E24B4B", "a": -0.2, "b": 5.2, "alpha": 0.40, "why": "carried"}],
        overlays=[
            {"kind": "number", "text": "116", "sub": "YEARS", "size_h": 0.09,
             "count": [0, 116], "dur": 1.3, "pos": [0.5, 0.36], "a": 0.15, "b": 5.0},
            P("armed_figure", [1.9, 50.4], 0.3, 5.0, pid="english-host", h=0.10),
        ])
    # grammar t=11 leader figurine
    add(id="b03_edward", role="setup",
        clauses=[("In 1337 the English king reached for France.", "the English king", 2.6),
                 ("He said the French crown was already his.", "the crown was his", 2.4)],
        moves=[[0.0, -0.6, 51.6, 7.4, "hard"], [2.3, -0.9, 51.4, 6.6, "glide"]],
        fills=[{"region": "United Kingdom", "col": "#E24B4B", "a": 0.1, "b": 5.2, "alpha": 0.46,
                "why": "the English claim"}],
        overlays=[
            {"kind": "chip", "text": "1337", "pos": [0.5, 0.22], "a": 0.1, "b": 5.0},
            P("armed_figure", [-0.7, 51.5], 0.25, 5.1, pid="edward", h=0.13, yaw=45),
            {"kind": "label", "text": "Edward", "geo": [-1.5, 51.7], "a": 0.4, "b": 5.0},
            {"kind": "label", "text": "London", "geo": [-0.12, 51.5], "a": 0.5, "b": 5.0, "fs": 0.85},
        ])
    add(id="b04_crossing", role="turn",
        clauses=[("His ships crossed the Channel toward Calais.", "ships cross the Channel", 2.6),
                 ("The army followed the fleet ashore.", "the army followed", 2.3)],
        moves=[[0.0, 0.2, 50.7, 5.6, "glide"], [2.4, 0.9, 50.6, 4.8, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": 0.2, "b": 5.2, "alpha": 0.28, "why": "the landing coast"}],
        overlays=[
            R([[-1.1, 50.35], [0.15, 50.55], [1.2, 50.72]], 0.15, 5.0, GOLD,
              flow=True, ends=True, reveal=1.6, head=True),
            P("warship", [-1.1, 50.35], 0.2, 5.0, pid="english-fleet", h=0.11, sea=True,
              track={"pts": [[-1.1, 50.35], [0.15, 50.55], [1.2, 50.72]], "dur": 3.4, "sea": True}),
            P("armed_figure", [1.55, 50.9], 1.6, 5.0, pid="english-host", h=0.10),
            {"kind": "label", "text": "Calais", "geo": [1.86, 50.96], "a": 1.4, "b": 5.0},
        ])
    # grammar t=25 soldiers charge
    add(id="b05_crecy", role="turn",
        clauses=[("At Crecy the French knights charged the bows.", "knights charged the bows", 2.7),
                 ("The English line did not break.", "the line held", 2.2)],
        moves=[[0.0, 1.85, 50.28, 3.6, "hard"], [2.4, 1.95, 50.24, 3.2, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": 0.05, "b": 5.2, "alpha": 0.22, "why": "the field"}],
        overlays=[
            R([[1.55, 50.26], [2.25, 50.22]], 0.15, 5.1, RED,
              style="front", dash=[18, 12], reveal=0.9, head=False),
            P("armed_figure", [1.62, 50.08], 0.2, 5.0, pid="french-charge", h=0.11,
              track={"pts": [[1.62, 50.08], [1.78, 50.16], [1.9, 50.23]], "dur": 2.2}),
            P("armed_figure", [1.78, 50.02], 0.35, 5.0, h=0.10,
              track={"pts": [[1.78, 50.02], [1.9, 50.12], [2.02, 50.2]], "dur": 2.3}),
            P("armed_figure", [2.05, 50.34], 0.15, 5.0, pid="english-host", h=0.11, lock=True),
            {"kind": "label", "text": "Crecy", "geo": [1.55, 50.38], "a": 0.2, "b": 5.0},
            {"kind": "pulse", "geo": [1.9, 50.23], "a": 2.3, "b": 5.0, "r": 0.08, "n": 3, "col": RED},
        ])
    add(id="b06_held", role="turn",
        clauses=[("The charge died in the mud.", "died in the mud", 2.2),
                 ("Poitiers, years later, went the same way.", "Poitiers went the same", 2.6)],
        moves=[[0.0, 1.95, 50.24, 3.2], [2.2, 1.2, 48.6, 6.4, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": -0.2, "b": 5.0, "alpha": 0.30, "why": "carried"}],
        overlays=[
            R([[1.9, 50.3], [1.2, 48.8], [0.4, 46.6]], 0.3, 5.0, RED,
              head=True, reveal=1.8, flow=True),
            P("armed_figure", [1.9, 50.3], 0.2, 4.8, pid="english-host", h=0.10,
              track={"pts": [[1.9, 50.3], [1.2, 48.8], [0.45, 46.7]], "dur": 3.6}),
            {"kind": "label", "text": "Poitiers", "geo": [0.34, 46.58], "a": 2.0, "b": 5.0},
        ])
    add(id="b07_decades", role="turn",
        clauses=[("Decades passed and the war just changed hands.", "decades changed hands", 2.6),
                 ("The border crawled south, then back north.", "south, then north", 2.4)],
        moves=[[0.0, 1.2, 48.4, 8.8], [2.3, 1.6, 48.9, 9.6, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": 0.1, "b": 5.2, "alpha": 0.38, "why": "the long war"},
               {"region": "United Kingdom", "col": "#E24B4B", "a": 0.4, "b": 5.2, "alpha": 0.34, "why": "the other crown"}],
        overlays=[
            R([[2.1, 50.4], [1.4, 49.2], [2.4, 48.2], [1.6, 47.2]], 0.2, 5.0, GOLD,
              head=True, reveal=2.0, flow=True),
            P("armed_figure", [2.0, 49.4], 0.3, 5.0, pid="english-host", h=0.10),
        ])
    add(id="b08_chaos", role="turn",
        clauses=[("The French crown was weak.", "a weak crown", 2.1),
                 ("Half the nobles were fighting each other.", "nobles fighting each other", 2.6)],
        moves=[[0.0, 2.0, 48.6, 7.2], [2.2, 2.3, 48.7, 6.4, "glide"]],
        fills=[{"region": "France", "col": "#8C3A3A", "a": 0.15, "b": 5.0, "alpha": 0.40,
                "wipe_angle": 20, "why": "the kingdom turning on itself"}],
        overlays=[
            P("armed_figure", [1.6, 48.4], 0.3, 4.8, h=0.10),
            P("armed_figure", [2.8, 49.0], 0.7, 4.8, h=0.10),
            {"kind": "label", "text": "Paris", "geo": [2.35, 48.86], "a": 0.3, "b": 4.8},
            {"kind": "pulse", "geo": [2.35, 48.86], "a": 1.2, "b": 4.6, "r": 0.07, "col": RED},
        ])
    # grammar t=51 Joan
    add(id="b09_joan", role="turn",
        clauses=[("Then a farm girl from Domremy stepped in.", "a girl from Domremy", 2.6),
                 ("No title. Just a claim that France could be saved.", "France could be saved", 2.6)],
        moves=[[0.0, 5.2, 48.5, 4.2, "hard"], [2.4, 5.4, 48.42, 3.6, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": 0.1, "b": 5.4, "alpha": 0.34, "why": "her country"}],
        overlays=[
            P("person_woman", [5.67, 48.44], 0.25, 5.2, pid="joan", h=0.13),
            {"kind": "label", "text": "Joan", "geo": [5.35, 48.62], "a": 0.45, "b": 5.2},
            {"kind": "label", "text": "Domremy", "geo": [5.85, 48.28], "a": 0.6, "b": 5.2, "fs": 0.85},
        ])
    add(id="b10_ride", role="turn",
        clauses=[("She rode west, toward the siege at Orleans.", "rode toward Orleans", 2.6),
                 ("Soldiers who had quit came back to the column.", "soldiers came back", 2.5)],
        moves=[[0.0, 4.6, 48.3, 5.2], [2.5, 2.6, 48.0, 5.6, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": -0.1, "b": 5.4, "alpha": 0.32, "why": "carried"}],
        overlays=[
            R([[5.5, 48.42], [4.2, 48.2], [2.8, 48.0], [1.95, 47.92]], 0.1, 5.2, GOLD,
              flow=True, head=True, reveal=2.4, ends=True),
            P("armed_figure", [5.5, 48.42], 0.15, 5.2, pid="joan", h=0.12, enter="ride",
              track={"pts": [[5.5, 48.42], [4.2, 48.2], [2.8, 48.0], [1.95, 47.92]], "dur": 3.8}),
            P("armed_figure", [5.35, 48.28], 0.4, 5.2, h=0.09,
              track={"pts": [[5.35, 48.28], [4.0, 48.05], [2.6, 47.9]], "dur": 3.6}),
            {"kind": "label", "text": "Orleans", "geo": [1.9, 47.75], "a": 1.8, "b": 5.2},
        ])
    add(id="b11_loire", role="payoff",
        clauses=[("The Loire forts lit up, one after another.", "forts lit one by one", 2.6),
                 ("She was wounded and went back to the field.", "wounded, then returned", 2.5)],
        moves=[[0.0, 1.9, 47.9, 4.4, "glide"], [2.4, 1.7, 47.7, 4.8, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": 0.05, "b": 5.3, "alpha": 0.30, "why": "the Loire"}],
        overlays=[
            R([[1.91, 47.90], [1.65, 47.70], [1.35, 47.55], [1.0, 47.48]], 0.15, 5.2, GOLD,
              style="flow", ends=True, reveal=2.2,
              stations=[{"geo": [1.91, 47.90], "name": "Orleans"},
                        {"geo": [1.65, 47.70], "name": "Jargeau"},
                        {"geo": [1.0, 47.48], "name": "Patay"}]),
            P("armed_figure", [2.25, 48.15], 0.2, 5.1, pid="joan", h=0.12, lock=True),
            {"kind": "pulse", "geo": [1.7, 47.75], "a": 2.0, "b": 4.6, "r": 0.06, "col": GOLD},
        ])
    add(id="b12_reims", role="payoff",
        clauses=[("At Reims she stood by Charles as he was crowned.", "crowned at Reims", 2.7),
                 ("Hope came back to the kingdom.", "hope came back", 2.2)],
        moves=[[0.0, 4.03, 49.26, 4.6, "glide"], [2.3, 4.1, 49.22, 4.0, "glide"]],
        fills=[{"region": "France", "col": "#2F6FE0", "a": 0.1, "b": 5.1, "alpha": 0.40, "why": "the coronation"}],
        overlays=[
            {"kind": "chip", "text": "1429", "pos": [0.5, 0.22], "a": 0.1, "b": 5.0},
            P("armed_figure", [4.03, 49.26], 0.3, 5.0, pid="joan", h=0.13),
            {"kind": "flag_card", "flag": "fr", "size_w": 0.20, "geo": [3.6, 49.45], "a": 0.6, "b": 5.0},
            {"kind": "label", "text": "Reims", "geo": [4.35, 49.05], "a": 0.4, "b": 5.0},
        ])
    add(id="b13_taken", role="turn",
        clauses=[("On the road to Compiegne the English took her.", "taken near Compiegne", 2.6),
                 ("The column stopped. Hers did not get away.", "the column stopped", 2.3)],
        moves=[[0.0, 2.8, 49.3, 4.8], [2.2, 2.4, 49.35, 4.2, "glide"]],
        fills=[{"region": "France", "col": "#3A78E6", "a": 0.05, "b": 5.1, "alpha": 0.28, "why": "the road"}],
        overlays=[
            R([[4.0, 49.25], [3.2, 49.35], [2.55, 49.42]], 0.1, 4.8, RED, head=True, reveal=1.4),
            P("armed_figure", [4.0, 49.25], 0.15, 4.6, pid="joan", h=0.12,
              track={"pts": [[4.0, 49.25], [3.2, 49.35], [2.6, 49.42]], "dur": 2.4}),
            {"kind": "label", "text": "Compiegne", "geo": [2.4, 49.55], "a": 0.8, "b": 4.8},
            {"kind": "pulse", "geo": [2.6, 49.42], "a": 2.5, "b": 4.8, "r": 0.07, "col": RED},
        ])
    add(id="b14_rouen", role="turn",
        clauses=[("At Rouen a church court condemned her.", "a court at Rouen", 2.4),
                 ("They burned her. She was nineteen.", "she was nineteen", 2.3)],
        moves=[[0.0, 1.1, 49.44, 3.8, "hard"], [2.2, 1.15, 49.42, 3.4, "glide"]],
        fills=[{"region": "France", "col": "#8C3A3A", "a": 0.1, "b": 5.0, "alpha": 0.34,
                "why": "the execution city"}],
        overlays=[
            {"kind": "number", "text": "19", "sub": "YEARS OLD", "count": [0, 19], "dur": 1.1,
             "size_h": 0.08, "pos": [0.72, 0.28], "a": 1.6, "b": 4.8},
            {"kind": "label", "text": "Rouen", "geo": [1.1, 49.44], "a": 0.2, "b": 4.8},
            {"kind": "blast", "look": "fire", "size": 0.16, "geo": [1.09, 49.44], "a": 1.5, "b": 4.2},
            P("armed_figure", [1.25, 49.52], 0.2, 1.4, pid="joan", h=0.11),
        ])
    add(id="b15_symbol", role="payoff",
        clauses=[("The fire did not hand France back to England.", "France was not handed back", 2.7),
                 ("She became the sign the armies marched under.", "the sign they marched under", 2.6)],
        moves=[[0.0, 1.5, 48.6, 8.2], [2.4, 1.8, 48.2, 9.0, "glide"]],
        fills=[{"region": "France", "col": "#2F6FE0", "a": 0.2, "b": 5.5, "alpha": 0.45, "why": "the kingdom that held"}],
        overlays=[
            P("armed_figure", [2.2, 48.4], 0.4, 5.3, h=0.11),
            {"kind": "flag_card", "flag": "fr", "size_w": 0.18, "geo": [2.6, 47.6], "a": 0.5, "b": 5.3},
        ])
    add(id="b16_reclaim", role="payoff",
        clauses=[("French columns walked the garrisons back to the coast.", "pushed back to the coast", 2.8),
                 ("The English road now ran toward the sea.", "back toward the sea", 2.4)],
        moves=[[0.0, 1.4, 49.2, 7.4], [2.5, 1.6, 50.0, 6.2, "glide"]],
        fills=[{"region": "France", "col": "#2F6FE0", "a": -0.1, "b": 5.4, "alpha": 0.40, "why": "carried"}],
        overlays=[
            R([[0.4, 46.6], [1.2, 48.2], [1.7, 49.6], [1.85, 50.7]], 0.15, 5.2, BLUE,
              head=True, reveal=2.2, flow=True, style="front"),
            P("armed_figure", [0.5, 46.8], 0.2, 5.2, h=0.10,
              track={"pts": [[0.5, 46.8], [1.2, 48.2], [1.75, 50.2]], "dur": 3.8}),
            {"kind": "label", "text": "Calais", "geo": [1.86, 50.95], "a": 2.2, "b": 5.2},
        ])
    # grammar t=96 flag-pin summary
    add(id="b17_close", role="payoff",
        clauses=[("By 1453 England held Calais, and nothing else.", "only Calais remained", 2.7),
                 ("A century of war, and France was still France.", "France was still France", 2.6)],
        moves=[[0.0, 1.0, 49.0, 11.0, "glide"], [2.6, 1.3, 48.6, 12.2, "glide"]],
        fills=[{"region": "France", "col": "#2F6FE0", "a": 0.1, "b": 5.6, "alpha": 0.48, "why": "the country that kept its crown"},
               {"region": "United Kingdom", "col": "#E24B4B", "a": 0.4, "b": 5.6, "alpha": 0.36, "why": "what England kept"}],
        overlays=[
            {"kind": "chip", "text": "1453", "pos": [0.5, 0.20], "a": 0.15, "b": 5.4},
            {"kind": "flag_card", "flag": "fr", "size_w": 0.20, "geo": [2.4, 47.2], "a": 0.4, "b": 5.4},
            {"kind": "flag_card", "flag": "gb", "size_w": 0.18, "geo": [-1.6, 52.6], "a": 0.7, "b": 5.4},
            {"kind": "label", "text": "Calais", "geo": [1.86, 50.95], "a": 0.8, "b": 5.4},
            P("armed_figure", [1.7, 50.6], 0.5, 5.3, h=0.09),
        ])
    return {
        "slug": "hyw_remake", "id": "hyw_remake",
        "title": "France and England, the long war (remake of -VWk5IDn3CA)",
        "subjects": ["France", "United Kingdom"],
        "zoom": 8.0, "extra": 0.28,
        "plates": ["uk_close", "uk_mid", "uk_wide"],
        "grade": {"land": [118, 122, 86], "sea": [36, 92, 112]},
        "note": "Paraphrase of GeoGlobeTales -VWk5IDn3CA. Grammar stamps: leader 11s, charge 25s, Joan 51s, flag summary 96s.",
        "sources": [
            "Sumption, The Hundred Years War (1337 claim, Crecy 1346, Poitiers 1356, Orleans and the Loire 1429, Reims coronation, Rouen 1431, Castillon 1453)",
            "Shot grammar stamps for -VWk5IDn3CA: leader figurine t=11, soldier charge t=25, Joan t=51, flag-pin closer t=96",
        ],
        "marks": [
            [1.2, "hook flags"], [11.0, "Edward"], [18.0, "channel fleet"],
            [25.0, "Crecy charge"], [32.0, "march south"], [40.0, "chaos"],
            [51.0, "Joan"], [58.0, "ride west"], [66.0, "Loire stations"],
            [73.0, "Reims"], [80.0, "taken"], [88.0, "Rouen"], [96.0, "flag close"],
        ],
        "beats": beats,
    }


def canada():
    beats = []

    def add(**kw):
        beats.append(kw)

    add(id="b01_hook", role="hook",
        clauses=[("The quiet border was not always quiet.", "not always quiet", 2.4),
                 ("The United States tried to take Canada more than once.", "tried more than once", 2.7),
                 ("Not a footnote. A habit, across two centuries.", "a habit, two centuries", 2.5)],
        moves=[[0.0, -90.0, 48.0, 28.0], [2.4, -86.0, 46.5, 24.0, "glide"]],
        fills=[{"region": "Canada", "col": "#E24B4B", "a": 0.25, "b": 5.4, "alpha": 0.40, "why": "one side of the border"},
               {"region": "United States of America", "col": "#3C78E8", "a": 0.6, "b": 5.4, "alpha": 0.38,
                "why": "the other side"}],
        overlays=[
            {"kind": "flag_card", "flag": "us", "size_w": 0.16, "geo": [-90.0, 40.0], "a": 0.2, "b": 5.2},
            {"kind": "flag_card", "flag": "ca", "size_w": 0.16, "geo": [-96.0, 52.0], "a": 0.55, "b": 5.2},
            {"kind": "label", "text": "Canada", "geo": [-76.0, 46.2], "a": 0.4, "b": 5.2},
            {"kind": "label", "text": "United States", "geo": [-78.5, 42.2], "a": 0.7, "b": 5.2, "fs": 0.9},
        ])
    # grammar t=12 archival sepia
    add(id="b02_1775", role="setup", state="sepia",
        clauses=[("In 1775 the colonies looked north.", "the colonies looked north", 2.4),
                 ("They wanted Quebec as a fourteenth colony.", "a fourteenth colony", 2.5),
                 ("Montreal first. Quebec City after that.", "Montreal, then Quebec", 2.4)],
        moves=[[0.0, -73.2, 45.6, 8.4, "hard"], [2.3, -72.6, 45.9, 7.6, "glide"]],
        fills=[{"region": "Canada", "col": "#C4A574", "a": 0.15, "b": 5.2, "alpha": 0.36, "why": "the 1775 target"}],
        overlays=[
            {"kind": "chip", "text": "1775", "pos": [0.5, 0.20], "a": 0.1, "b": 5.0},
            R([[-73.45, 44.3], [-73.55, 45.05], [-73.57, 45.50]], 0.2, 5.0, BLUE,
              head=True, reveal=1.6, flow=True),
            P("armed_figure", [-73.45, 44.3], 0.25, 5.0, pid="champlain", h=0.11,
              track={"pts": [[-73.45, 44.3], [-73.55, 45.05], [-73.57, 45.50]], "dur": 3.2}),
            {"kind": "label", "text": "Montreal", "geo": [-73.9, 45.55], "a": 1.6, "b": 5.0},
        ])
    add(id="b03_maine", role="turn",
        clauses=[("A second army walked the Maine woods in winter.", "through the Maine woods", 2.7),
                 ("The supply line was a string of camps, then nothing.", "camps, then nothing", 2.5)],
        moves=[[0.0, -71.4, 45.8, 6.8], [2.4, -71.15, 46.4, 6.0, "glide"]],
        fills=[{"region": "United States of America", "col": "#3C78E8", "a": 0.1, "b": 5.4, "alpha": 0.28,
                "why": "the march started in Maine"},
               {"region": "Canada", "col": "#E24B4B", "a": 0.4, "b": 5.4, "alpha": 0.30, "why": "Quebec was the aim"}],
        overlays=[
            R([[-69.8, 44.8], [-70.4, 45.6], [-70.9, 46.3], [-71.21, 46.81]], 0.15, 5.2, GOLD,
              style="flow", ends=True, reveal=2.4,
              stations=[{"geo": [-69.8, 44.8], "name": "Maine"},
                        {"geo": [-70.6, 45.9], "name": "Kennebec"},
                        {"geo": [-71.21, 46.81], "name": "Quebec"}]),
            P("armed_figure", [-69.8, 44.8], 0.3, 5.2, pid="maine", h=0.11,
              track={"pts": [[-69.8, 44.8], [-70.4, 45.6], [-70.9, 46.2]], "dur": 3.4}),
        ])
    # grammar t=17 flag cards, and the failed assault
    add(id="b04_fail", role="turn",
        clauses=[("Cold and hunger arrived before the army did.", "cold and hunger", 2.5),
                 ("They attacked Quebec and were thrown back.", "Quebec threw them back", 2.5)],
        moves=[[0.0, -71.21, 46.81, 4.2, "glide"], [2.3, -71.3, 46.7, 4.6, "glide"]],
        fills=[{"region": "Canada", "col": "#E24B4B", "a": 0.1, "b": 5.2, "alpha": 0.42, "why": "the city that held"}],
        overlays=[
            {"kind": "flag_card", "flag": "ca", "size_w": 0.18, "geo": [-71.0, 47.05], "a": 0.2, "b": 5.0},
            {"kind": "flag_card", "flag": "us", "size_w": 0.16, "geo": [-71.55, 46.45], "a": 0.45, "b": 5.0},
            P("armed_figure", [-71.05, 46.55], 0.3, 5.0, pid="maine", h=0.11),
            {"kind": "pulse", "geo": [-71.21, 46.81], "a": 1.8, "b": 4.8, "r": 0.08, "col": RED},
            {"kind": "label", "text": "Quebec", "geo": [-71.21, 46.81], "a": 0.3, "b": 5.0},
        ])
    add(id="b05_retreat", role="turn",
        clauses=[("The column turned around and walked south.", "they walked south", 2.4),
                 ("Canada stayed British.", "Canada stayed British", 2.2)],
        moves=[[0.0, -71.6, 46.2, 6.4], [2.2, -72.8, 45.4, 7.4, "glide"]],
        fills=[{"region": "Canada", "col": "#E24B4B", "a": -0.1, "b": 4.8, "alpha": 0.40, "why": "carried"}],
        overlays=[
            R([[-71.2, 46.75], [-72.0, 45.9], [-73.4, 45.0]], 0.15, 4.6, BLUE,
              head=True, reveal=1.5),
            P("armed_figure", [-71.2, 46.75], 0.2, 4.6, pid="maine", h=0.10,
              track={"pts": [[-71.2, 46.75], [-72.0, 45.9], [-73.3, 45.05]], "dur": 3.2}),
            {"kind": "label", "text": "Montreal", "geo": [-73.57, 45.50], "a": 1.5, "b": 4.6},
        ])
    add(id="b06_1812", role="turn",
        clauses=[("In 1812 Britain was busy fighting Napoleon.", "Britain was busy", 2.5),
                 ("Washington looked north and called it an easy march.", "called it an easy march", 2.6)],
        moves=[[0.0, -79.5, 43.4, 10.5, "hard"], [2.4, -80.2, 43.2, 9.6, "glide"]],
        fills=[{"region": "United States of America", "col": "#3C78E8", "a": 0.15, "b": 5.3, "alpha": 0.36,
                "why": "the 1812 attacker"},
               {"region": "Canada", "col": "#E24B4B", "a": 0.45, "b": 5.3, "alpha": 0.36, "why": "the country in the way"}],
        overlays=[
            {"kind": "chip", "text": "1812", "pos": [0.5, 0.20], "a": 0.1, "b": 5.1},
            P("armed_figure", [-83.0, 42.35], 0.4, 5.1, h=0.10),
            {"kind": "label", "text": "Detroit", "geo": [-83.05, 42.33], "a": 0.5, "b": 5.1, "fs": 0.85},
        ])
    add(id="b07_three", role="turn",
        clauses=[("Three columns stepped off at once.", "three columns stepped off", 2.3),
                 ("Detroit, Niagara, and the St Lawrence.", "Detroit, Niagara, St Lawrence", 2.6)],
        moves=[[0.0, -79.0, 43.6, 8.8], [2.5, -78.2, 43.8, 8.2, "glide"]],
        fills=[{"region": "Canada", "col": "#E24B4B", "a": 0.1, "b": 5.2, "alpha": 0.34, "why": "where the columns pointed"},
               {"region": "United States of America", "col": "#3C78E8", "a": 0.1, "b": 5.2, "alpha": 0.30,
                "why": "where they started"}],
        overlays=[
            R([[-83.15, 42.15], [-83.05, 42.33], [-82.9, 42.45]], 0.15, 5.0, BLUE, head=True, reveal=1.1),
            R([[-79.05, 43.05], [-79.07, 43.16], [-79.1, 43.28]], 0.45, 5.0, BLUE, head=True, reveal=1.1),
            R([[-76.2, 44.1], [-75.6, 44.6], [-74.8, 45.1]], 0.75, 5.0, BLUE, head=True, reveal=1.2),
            P("armed_figure", [-83.15, 42.15], 0.2, 5.0, pid="detroit", h=0.10,
              track={"pts": [[-83.15, 42.15], [-83.02, 42.32], [-82.92, 42.42]], "dur": 2.8}),
            P("armed_figure", [-79.05, 43.05], 0.5, 5.0, pid="niagara", h=0.10,
              track={"pts": [[-79.05, 43.05], [-79.08, 43.16], [-79.1, 43.26]], "dur": 2.6}),
            P("armed_figure", [-76.2, 44.1], 0.8, 5.0, pid="lawrence", h=0.10,
              track={"pts": [[-76.2, 44.1], [-75.6, 44.55], [-75.0, 44.95]], "dur": 2.8}),
        ])
    add(id="b08_front", role="turn",
        clauses=[("A line drew itself along the lakes.", "a line along the lakes", 2.4),
                 ("Organized militia stood on the far bank.", "militia on the far bank", 2.5)],
        moves=[[0.0, -80.0, 43.4, 9.4], [2.3, -79.4, 43.5, 8.6, "glide"]],
        fills=[{"region": "Canada", "col": "#E24B4B", "a": 0.1, "b": 5.1, "alpha": 0.40, "why": "the bank that held"}],
        overlays=[
            R([[-83.1, 42.35], [-81.2, 42.7], [-79.1, 43.25], [-76.4, 44.3], [-74.2, 45.0]],
              0.15, 5.0, RED, style="front", dash=[16, 10], reveal=2.0, head=False),
            P("armed_figure", [-79.2, 43.35], 0.8, 5.0, h=0.11, lock=True),
            P("armed_figure", [-81.4, 42.85], 1.1, 5.0, h=0.10),
            {"kind": "label", "text": "Niagara", "geo": [-79.07, 43.09], "a": 0.4, "b": 5.0, "fs": 0.85},
        ])
    add(id="b09_detroit", role="turn",
        clauses=[("Detroit surrendered after a short siege.", "Detroit surrendered", 2.4),
                 ("The Niagara crossing was thrown back down the bank.", "Niagara was thrown back", 2.6)],
        moves=[[0.0, -83.0, 42.33, 3.8, "hard"], [2.4, -82.9, 42.36, 3.4, "glide"]],
        fills=[{"region": "United States of America", "col": "#3C78E8", "a": 0.1, "b": 5.2, "alpha": 0.32,
                "why": "the fort that gave up"}],
        overlays=[
            R([[-82.9, 42.45], [-83.02, 42.33], [-83.1, 42.2]], 0.2, 5.0, RED, head=True, reveal=1.3),
            P("armed_figure", [-82.9, 42.45], 0.25, 5.0, pid="detroit", h=0.12,
              track={"pts": [[-82.9, 42.45], [-83.02, 42.33]], "dur": 2.2}),
            {"kind": "label", "text": "Detroit", "geo": [-83.05, 42.33], "a": 0.3, "b": 5.0},
            {"kind": "pulse", "geo": [-83.05, 42.33], "a": 2.0, "b": 4.8, "r": 0.09, "col": RED},
        ])
    add(id="b10_chesapeake", role="turn",
        clauses=[("After Napoleon fell, British ships came west.", "British ships came west", 2.6),
                 ("They sailed up toward the Chesapeake.", "up the Chesapeake", 2.3)],
        moves=[[0.0, -75.4, 37.0, 6.2, "hard"], [2.4, -75.5, 37.15, 5.4, "glide"]],
        fills=[{"region": "United States of America", "col": "#3C78E8", "a": 0.1, "b": 5.1, "alpha": 0.30,
                "why": "the coast they sailed toward"}],
        overlays=[
            R([[-74.6, 36.4], [-75.1, 36.8], [-75.55, 37.15]], 0.15, 5.0, GOLD,
              flow=True, ends=True, reveal=1.8, head=True),
            P("warship", [-74.6, 36.4], 0.2, 5.0, pid="british-fleet", h=0.12, sea=True,
              track={"pts": [[-74.6, 36.4], [-75.1, 36.8], [-75.55, 37.15]], "dur": 3.2, "sea": True}),
            {"kind": "label", "text": "Chesapeake", "geo": [-76.1, 37.5], "a": 1.2, "b": 5.0, "fs": 0.85},
        ])
    add(id="b11_washington", role="turn",
        clauses=[("Washington burned, the president's house with it.", "Washington burned", 2.5),
                 ("The offensive had changed sides.", "the offensive changed sides", 2.4)],
        moves=[[0.0, -77.04, 38.91, 4.4, "glide"], [2.2, -77.0, 38.88, 3.8, "glide"]],
        fills=[{"region": "United States of America", "col": "#8C3A3A", "a": 0.1, "b": 5.1, "alpha": 0.34,
                "why": "the capital that burned"}],
        overlays=[
            {"kind": "label", "text": "Washington", "geo": [-77.04, 38.91], "a": 0.2, "b": 5.0},
            {"kind": "blast", "look": "fire", "size": 0.18, "geo": [-77.04, 38.91], "a": 0.8, "b": 3.6},
            {"kind": "pulse", "geo": [-77.04, 38.91], "a": 0.7, "b": 4.6, "r": 0.1, "col": RED},
            P("armed_figure", [-76.7, 38.75], 0.4, 4.8, h=0.11),
        ])
    add(id="b12_raids", role="turn",
        clauses=[("Years later, small bands tried the rivers again.", "small bands tried again", 2.6),
                 ("No plan, no support, and no second day.", "no plan, no support", 2.4)],
        moves=[[0.0, -79.2, 43.3, 6.8, "hard"], [2.3, -79.3, 43.25, 6.2, "glide"]],
        fills=[{"region": "Canada", "col": "#E24B4B", "a": 0.1, "b": 5.2, "alpha": 0.36, "why": "the border they crossed"},
               {"region": "United States of America", "col": "#3C78E8", "a": 0.1, "b": 5.2, "alpha": 0.28,
                "why": "the side they left"}],
        overlays=[
            R([[-79.15, 43.0], [-79.08, 43.12]], 0.2, 3.2, BLUE, head=True, reveal=0.8),
            R([[-80.6, 42.7], [-80.4, 42.85]], 0.6, 3.4, BLUE, head=True, reveal=0.7),
            P("armed_figure", [-79.15, 43.0], 0.25, 3.0, h=0.10,
              track={"pts": [[-79.15, 43.0], [-79.08, 43.12]], "dur": 1.6}),
            P("armed_figure", [-80.6, 42.7], 0.55, 3.2, h=0.10,
              track={"pts": [[-80.6, 42.7], [-80.42, 42.82]], "dur": 1.5}),
            {"kind": "label", "text": "Niagara", "geo": [-79.07, 43.25], "a": 0.4, "b": 5.0, "fs": 0.85},
        ])
    add(id="b13_red", role="turn",
        clauses=[("War Plan Red drew the next invasion in ink.", "War Plan Red", 2.5),
                 ("Stations, roads, and not one soldier on the move.", "ink, and no soldiers", 2.6)],
        moves=[[0.0, -78.5, 44.5, 12.0], [2.5, -77.5, 44.8, 11.0, "glide"]],
        state="blueprint",
        fills=[{"region": "Canada", "col": "#5B8DEF", "a": 0.2, "b": 5.4, "alpha": 0.28, "why": "the plan's target"},
               {"region": "United States of America", "col": "#5B8DEF", "a": 0.2, "b": 5.4, "alpha": 0.22,
                "why": "the plan's start line"}],
        overlays=[
            {"kind": "chip", "text": "RED", "pos": [0.5, 0.18], "a": 0.1, "b": 5.2},
            R([[-76.5, 42.4], [-75.8, 43.6], [-74.4, 45.0], [-73.6, 45.5], [-71.2, 46.8]],
              0.2, 5.2, GOLD, style="flow", dash=[14, 12], reveal=2.4, head=False, ends=True,
              stations=[{"geo": [-76.5, 42.4], "name": "Albany"},
                        {"geo": [-73.6, 45.5], "name": "Montreal"},
                        {"geo": [-71.2, 46.8], "name": "Quebec"}]),
        ])
    add(id="b14_allies", role="payoff",
        clauses=[("Then a different war started in Europe.", "a different war", 2.3),
                 ("The plan stayed in the drawer.", "the plan stayed drawer", 2.3)],
        moves=[[0.0, -77.5, 44.8, 11.0], [2.2, -78.2, 44.4, 12.0, "glide"]],
        fills=[{"region": "Canada", "col": "#E24B4B", "a": 0.15, "b": 4.8, "alpha": 0.34, "why": "still on the map"},
               {"region": "United States of America", "col": "#3C78E8", "a": 0.15, "b": 4.8, "alpha": 0.32,
                "why": "still on the map"}],
        overlays=[
            {"kind": "flag_card", "flag": "us", "size_w": 0.16, "geo": [-80.5, 42.6], "a": 0.3, "b": 4.6},
            {"kind": "flag_card", "flag": "ca", "size_w": 0.16, "geo": [-75.5, 46.0], "a": 0.5, "b": 4.6},
            P("armed_figure", [-79.0, 43.4], 0.4, 4.6, h=0.09),
        ])
    add(id="b15_close", role="payoff",
        clauses=[("The armies that might have met here met in Europe.", "they met in Europe", 2.6),
                 ("The long border is the one they failed to erase.", "the border they failed to erase", 2.7)],
        moves=[[0.0, -78.0, 44.0, 13.5], [2.6, -77.4, 44.4, 14.2, "glide"]],
        fills=[{"region": "Canada", "col": "#E24B4B", "a": 0.1, "b": 5.6, "alpha": 0.42, "why": "the closer"},
               {"region": "United States of America", "col": "#3C78E8", "a": 0.35, "b": 5.6, "alpha": 0.38,
                "why": "the closer"}],
        overlays=[
            R([[-83.0, 42.3], [-79.1, 43.2], [-76.2, 44.4], [-73.5, 45.2]], 0.3, 5.4, GOLD,
              style="front", dash=[18, 14], reveal=1.6, head=False),
            {"kind": "flag_card", "flag": "us", "size_w": 0.18, "pos": [0.28, 0.30], "a": 0.2, "b": 5.4},
            {"kind": "flag_card", "flag": "ca", "size_w": 0.18, "pos": [0.72, 0.30], "a": 0.45, "b": 5.4},
            {"kind": "label", "text": "Canada", "geo": [-75.2, 46.4], "a": 0.5, "b": 5.4},
            P("armed_figure", [-79.4, 43.5], 0.6, 5.2, h=0.09),
        ])
    return {
        "slug": "canada_invasion_remake", "id": "canada_invasion_remake",
        "title": "How the invasion of Canada failed (remake of DOYcuJz1DJ4)",
        "subjects": ["Canada", "United States of America"],
        "zoom": 12.0, "extra": 0.22,
        "plates": ["na_east", "na_east_wide", "world_z4"],
        "grade": {"land": [112, 118, 84], "sea": [34, 88, 108]},
        "note": "Paraphrase of GeoGlobeTales DOYcuJz1DJ4. Grammar stamps: archival flip t=12, flag cards t=17.",
        "sources": [
            "NPS, A Mere Matter of Marching (1775 Montgomery/Arnold; 1812 Hull at Detroit, Queenston, Chesapeake)",
            "US War Plan Red (interwar color plan, never executed)",
            "Shot grammar stamps for DOYcuJz1DJ4: archival flash t=12, flag cards t=17",
        ],
        "marks": [
            [1.0, "hook flags"], [8.0, "1775 sepia"], [14.0, "Maine supply"],
            [20.0, "Quebec flags"], [27.0, "retreat"], [34.0, "1812"],
            [41.0, "three columns"], [48.0, "front"], [55.0, "Detroit"],
            [62.0, "fleet"], [69.0, "Washington"], [76.0, "raids"],
            [83.0, "plan red"], [92.0, "border close"],
        ],
        "beats": beats,
    }


def main():
    import importlib.util
    p = Path(__file__).with_name("_measured_remakes.py")
    spec = importlib.util.spec_from_file_location("measured_remakes", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for s in (mod.hyw_measured(), mod.canada_measured()):
        build(s)


if __name__ == "__main__":
    main()
