"""Narration timeline: word-accurate timings shared by the renderer and the audio builder.

`build_audio.py` writes out/timing.json (Edge-TTS WordBoundary events for every spoken line).
`Scene` reads the same file, so every visual beat (border draw, odometer, pin drop, golf ball,
CTA) is locked to the word that motivates it instead of to a guessed constant.
"""
from __future__ import annotations

import json
import re
from typing import Dict, List, Tuple

PUNCT = re.compile(r"[^a-z0-9']")


def norm(w: str) -> str:
    return PUNCT.sub("", w.lower())


class Timing:
    def __init__(self, path: str):
        with open(path, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        self.duration: float = float(d["duration"])
        self.lines: Dict[str, dict] = {l["key"]: l for l in d["lines"]}
        self.words: List[dict] = d["words"]

    # ---------------------------------------------------------------- lookup
    def line(self, key: str) -> dict:
        return self.lines[key]

    def span(self, key: str, phrase: str, nth: int = 0) -> Tuple[float, float]:
        """Absolute (start, end) of a word sequence inside one line."""
        ln = self.lines[key]
        toks = [norm(t) for t in phrase.split()]
        ws = ln["words"]
        hits: List[Tuple[float, float]] = []
        for i in range(len(ws) - len(toks) + 1):
            if all(norm(ws[i + j]["w"]) == toks[j] for j in range(len(toks))):
                last = ws[i + len(toks) - 1]
                hits.append((ln["start"] + ws[i]["t"], ln["start"] + last["t"] + last["d"]))
        if not hits:
            raise KeyError(f"{phrase!r} not in {key}: {' '.join(w['w'] for w in ws)}")
        return hits[min(nth, len(hits) - 1)]

    def at(self, key: str, phrase: str, nth: int = 0) -> float:
        return self.span(key, phrase, nth)[0]

    def word_ends(self, key: str, phrase: str) -> float:
        return self.span(key, phrase)[1]

    # ---------------------------------------------------------------- subtitles
    def cards(self, key: str, max_words: int = 4, max_chars: int = 26) -> List[Tuple[float, float, List[dict]]]:
        """Split a spoken line into short caption cards of whole words (word-synced karaoke)."""
        ln = self.lines[key]
        ws = ln["words"]
        out: List[Tuple[float, float, List[dict]]] = []
        cur: List[dict] = []
        chars = 0
        for w in ws:
            w = dict(w)
            w["ta"] = ln["start"] + w["t"]
            add = len(w["w"]) + (1 if cur else 0)
            hard_break = bool(cur) and cur[-1]["w"].endswith((".", "?", "!"))
            if cur and (len(cur) >= max_words or chars + add > max_chars or hard_break):
                last = cur[-1]
                out.append((ln["start"] + cur[0]["t"], ln["start"] + last["t"] + last["d"], cur))
                cur, chars = [], 0
                add = len(w["w"])
            cur.append(w)
            chars += add
        if cur:
            last = cur[-1]
            out.append((ln["start"] + cur[0]["t"], ln["start"] + last["t"] + last["d"], cur))
        return out


# ---------------------------------------------------------------- beats
def beats(tm: Timing) -> Dict[str, float]:
    """Visual/audio beats, each pinned to the word that motivates it."""
    s = tm.span
    b: Dict[str, float] = {}
    b["map_in"] = max(tm.lines["l1"]["end"] + 0.30, tm.lines["l2"]["start"] - 0.45)
    b["map_in"] = min(b["map_in"], tm.lines["l2"]["start"] - 0.15)
    b["flag_us"] = b["map_in"] + 0.50
    b["flag_ca"] = b["flag_us"] + 0.80
    b["border_start"] = s("l2", "the border")[0] - 0.15
    b["border_meet"] = s("l2", "kilometers")[1]        # two heads meet on the word "kilometers"
    b["odo_start"] = s("l2", "8,891")[0] + 0.04
    b["odo_end"] = b["border_meet"]
    b["card_in"] = b["odo_start"] - 0.55
    b["card_out"] = tm.lines["l2"]["end"] + 0.50
    b["mystery"] = tm.lines["l3"]["start"] - 0.30
    b["pin_drop"] = s("l3", "truly unbelievable")[0] - 0.10
    b["pin_land"] = b["pin_drop"] + 0.62
    b["chip1"] = s("l3", "no military defenses")[0]
    b["chip2"] = s("l3", "no barbed wire")[0]
    b["chip3"] = s("l3", "no soldiers")[0]
    b["town"] = tm.lines["l4"]["start"] - 0.28
    b["streets"] = s("l4", "through streets")[0] - 0.10
    b["library"] = s("l4", "libraries")[0] - 0.10
    b["golf"] = s("l4", "golf courses")[0] - 0.05
    b["ball"] = s("l4", "stanstead")[0] - 0.20
    b["lands"] = s("l4", "lands in the united states")[0]
    b["outro"] = tm.lines["l5"]["start"] - 0.35
    b["title"] = s("l5", "international boundary")[0] - 0.10
    b["trust"] = s("l5", "guarded only by mutual trust")[0]
    b["cta"] = s("l5", "subscribe")[0] - 0.15
    b["fade_out"] = tm.duration - 1.15
    b["end"] = tm.duration
    return b
