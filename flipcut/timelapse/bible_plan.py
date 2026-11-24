#!/usr/bin/env python3
"""Shared clock for the Bible 5 Empires v2 film (video + audio read this).

Cut length = lead-in + the line's own measured speech + breathing room, clamped
to 3.5-5.0 s. The two 0.45 s step-zooms sit centred on the S2<->S1 cut edges.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TTS = json.loads((HERE / "out_bible_video" / "tts.json").read_text())

FPS = 30

# The service's WordBoundary clock runs ~55 ms ahead of what the decoded MP3
# actually plays (24 kHz frame padding + attack); measured on all 7 lines.
WORD_DELAY = 0.055

# display token, gold emphasis, how many spoken words it covers
SUBS = [
    [("ONE", 0, 1), ("CITY.", 0, 1), ("FIVE", 0, 1), ("EMPIRES.", 0, 1),
     ("1,500", 1, 2), ("YEARS.", 1, 1)],
    [("FIRST", 0, 1), ("CAME", 0, 1), ("PHARAOH'S", 1, 1), ("ARMY.", 0, 1)],
    [("THE", 0, 1), ("HOMELAND", 0, 1), ("SPLIT", 1, 1), ("IN", 0, 1), ("TWO.", 0, 1)],
    [("ASSYRIA", 0, 1), ("WIPED", 1, 1), ("OUT", 1, 1), ("THE", 0, 1), ("NORTH.", 0, 1)],
    [("BABYLON", 0, 1), ("BURNED", 1, 1), ("JERUSALEM.", 0, 1)],
    [("CYRUS", 1, 1), ("SENT", 0, 1), ("THE", 0, 1), ("EXILES", 1, 1), ("HOME.", 0, 1)],
    [("THEN", 0, 1), ("ROME", 1, 1), ("TOOK", 0, 1), ("OVER.", 0, 1)],
]

CUTS = [
    dict(tag="01", kind="intro", stage="S2", year=-1500, lead=0.45, dur=5.00, arrival=None,
         name="JERUSALEM", year_txt="1500 BC – AD 100", hook="THE CITY AT THE CENTER OF EMPIRES",
         name_size=104, year_size=84, pin_from="gold", pin_to="gold", pin_shift=None),
    dict(tag="02", kind="egypt", stage="S2", year=-1400, lead=0.40, dur=4.10, arrival=1.70,
         name="EGYPT", year_txt="1400 BC", hook="CANAAN UNDER THE PHARAOHS",
         pin_from="gold", pin_to="egypt", pin_shift=1.70),
    dict(tag="03", kind="israel", stage="S1", year=-900, lead=0.40, dur=3.70, arrival=None,
         name="ISRAEL & JUDAH", year_txt="900 BC", hook="THE HOMELAND DIVIDES",
         pin_from="egypt", pin_to="judah", pin_shift=0.62),
    dict(tag="04", kind="assyria", stage="S2", year=-722, lead=0.40, dur=4.00, arrival=1.70,
         name="ASSYRIAN EMPIRE", year_txt="722 BC", hook="NORTHERN ISRAEL FALLS",
         pin_from="judah", pin_to="assyria", pin_shift=1.70),
    dict(tag="05", kind="babylon", stage="S2", year=-586, lead=0.40, dur=3.90, arrival=1.45,
         name="BABYLONIAN EMPIRE", year_txt="586 BC", hook="JERUSALEM DESTROYED",
         pin_from="assyria", pin_to="babylon", pin_shift=1.45),
    dict(tag="06", kind="persia", stage="S2", year=-539, lead=0.40, dur=4.10, arrival=1.52,
         name="PERSIAN EMPIRE", year_txt="539 BC", hook="CYRUS ALLOWS RETURN",
         pin_from="babylon", pin_to="persia", pin_shift=1.52),
    dict(tag="07", kind="rome", stage="S2", year=100, lead=0.40, dur=3.80, arrival=1.32,
         name="ROMAN EMPIRE", year_txt="AD 100", hook="NEW TESTAMENT ERA",
         pin_from="persia", pin_to="rome", pin_shift=1.32),
]

_t = 0.0
for i, c in enumerate(CUTS):
    c["i"] = i
    c["t0"] = round(_t, 4)
    _t += c["dur"]
    c["t1"] = round(_t, 4)
    c["line_t0"] = round(c["t0"] + c["lead"], 4)          # voice starts
    c["arr_t"] = None if c["arrival"] is None else round(c["t0"] + c["arrival"], 4)
    c["pin_at"] = None if c["pin_shift"] is None else round(c["t0"] + c["pin_shift"], 4)
    c["sub"] = SUBS[i]
    c["words"] = TTS[i]["words"]
    c["speech_end"] = round(c["line_t0"] + TTS[i]["speech_end"], 4)
    # absolute word clock: each display token from its first spoken word to the next token's
    k = 0
    toks = []
    for disp, emph, n in c["sub"]:
        w0 = c["words"][k]
        k2 = min(k + n, len(c["words"])) - 1
        w1 = c["words"][k2]
        toks.append(dict(disp=disp, emph=emph, n=n,
                         t0=round(c["line_t0"] + w0["t"] + WORD_DELAY, 4),
                         t1=round(c["line_t0"] + w1["t"] + w1["d"] + WORD_DELAY, 4),
                         spoken=[w["text"] for w in c["words"][k:k + n]]))
        k += n
    c["tokens"] = toks
    if k != len(c["words"]):
        raise SystemExit(f"cut {c['tag']}: token groups cover {k} of {len(c['words'])} words")

TOTAL = round(sum(c["dur"] for c in CUTS), 4)
NF = int(round(TOTAL * FPS))

ZOOMS = [dict(cut_a=1, cut_b=2, t=round(CUTS[2]["t0"], 4), d=0.45, frm="S2", to="S1"),
         dict(cut_a=2, cut_b=3, t=round(CUTS[3]["t0"], 4), d=0.45, frm="S1", to="S2")]
for z in ZOOMS:
    z["t0"] = round(z["t"] - z["d"] / 2, 4)
    z["t1"] = round(z["t"] + z["d"] / 2, 4)

# clash accents for the mix (impact), and the cut-edge whooshes
IMPACTS = [c["arr_t"] for c in CUTS if c["arr_t"]]
CUT_EDGES = [c["t0"] for c in CUTS[1:]]


def cut_at(t):
    for c in CUTS:
        if c["t0"] <= t < c["t1"]:
            return c
    return CUTS[-1]


def zoom_at(t):
    for z in ZOOMS:
        if z["t0"] <= t < z["t1"]:
            return z
    return None


def year_at(t):
    """The rail marker keeps moving through every cut edge, never jumps."""
    prev = CUTS[0]["year"]
    for c in CUTS[1:]:
        w0, w1 = c["t0"] - 0.28, c["t0"] + 0.28
        if t < w0:
            return prev
        if t < w1:
            u = (t - w0) / (w1 - w0)
            u = u * u * (3 - 2 * u)
            return prev + (c["year"] - prev) * u
        prev = c["year"]
    return CUTS[-1]["year"]


def report():
    print(f"total {TOTAL}s  {NF} frames @ {FPS}fps")
    for c in CUTS:
        print(f"{c['tag']} {c['t0']:6.2f}-{c['t1']:6.2f} ({c['dur']:.2f}s) voice {c['line_t0']:.2f} "
              f"speech_end {c['speech_end']:.2f} arr {c['arr_t']}")
    print("zooms", [(z["t0"], z["t1"]) for z in ZOOMS])


if __name__ == "__main__":
    report()
