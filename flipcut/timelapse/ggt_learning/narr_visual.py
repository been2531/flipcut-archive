#!/usr/bin/env python3
"""Narration -> visual selector (request §9, R-NARR-VIS-1..4).

The user's rule: *what the narration says must be visible*. A comparison is the two spoken
values, set as editorial type (a chevron and a hairline between them), not a chart. The script
of an episode is written by hand today, so every beat relied on the author remembering to add
the icon, the counter or the figure — the red_sea review found five segments whose concept had
no visual at all (helicopter, insurance prices, lines pulling out, "two weeks", "tripled",
26,434 vs 13,213).

This module reads the narration's own word timeline and classifies each segment's concepts into
general types, then maps each type to something drawable:

    number / unit          -> a number placed at the word that says it (R-NARR-VIS-2)
    comparison / ratio     -> the two spoken values, chevron, hairline (R-NARR-VIS-3)
    duration ("two weeks") -> a hairline timeline plus the period in type
    actor / tool (noun)    -> the asset bank's own icon for that noun (no hand mapping)
    action (rise / exit / strike) -> a map annotation primitive
    and, for a segment where nothing new would appear, a pulse at the beat's subject
                              (R-NARR-VIS-4: every segment window gets a new or changing element)

Nothing here branches on an episode, a place or a word of the script: the lexicon below maps
*English concept words* to visual primitives (that is a language, not a topic), and the actor
icons come from `assets_docu/manifest.json` ids. A new topic gets the same treatment without a
line of code.

Thresholds: none. Placement offsets live in `rules.yaml:narration_visual` as layout (like the
existing callout offsets), and nothing here is a quality threshold. The reference distribution
of "how many segments carry a new visual" is not measured in this repo (no reference mp4 on the
box), so the output marks it `unmeasured` and `qc_narr_visual.py` measures ours from pixels.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BANK_MANIFEST = HERE.parent / "assets_docu" / "manifest.json"

# --------------------------------------------------------------------------- lexicon

ONES = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
        "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
        "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
        "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
        "seventy": 70, "eighty": 80, "ninety": 90}
SCALES = {"hundred": 1e2, "thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12}

# unit word -> (number kind, suffix, family)
UNITS = {
    "percent": ("percent", "%", "share"), "percentage": ("percent", "%", "share"),
    "kilometers": ("quantity", "km", "distance"), "kilometer": ("quantity", "km", "distance"),
    "kilometres": ("quantity", "km", "distance"), "km": ("quantity", "km", "distance"),
    "miles": ("quantity", "mi", "distance"), "mile": ("quantity", "mi", "distance"),
    "meters": ("quantity", "m", "distance"), "metres": ("quantity", "m", "distance"),
    "dollars": ("count", "$", "money"), "dollar": ("count", "$", "money"),
    "weeks": ("count", "", "duration"), "week": ("count", "", "duration"),
    "days": ("count", "", "duration"), "day": ("count", "", "duration"),
    "hours": ("count", "", "duration"), "hour": ("count", "", "duration"),
    "months": ("count", "", "duration"), "month": ("count", "", "duration"),
    "years": ("count", "", "duration"), "year": ("count", "", "duration"),
    "ships": ("count", "", "count"), "ship": ("count", "", "count"),
    "vessels": ("count", "", "count"), "vessel": ("count", "", "count"),
}
DURATION_DAYS = {"week": 7.0, "weeks": 7.0, "day": 1.0, "days": 1.0, "month": 30.0,
                 "months": 30.0, "hour": 1 / 24.0, "hours": 1 / 24.0, "year": 365.0,
                 "years": 365.0}
CURRENCY_MUL = {"dollars": 1.0, "dollar": 1.0}

# comparator cue -> factor applied to the *base* to reach the spoken value
FACTORS = {"tripled": 3.0, "triple": 3.0, "triples": 3.0, "doubled": 2.0, "double": 2.0,
           "quadrupled": 4.0, "twice": 2.0, "half": 0.5, "halved": 0.5, "third": 1 / 3.0,
           "thirds": 1 / 3.0, "quarter": 0.25}

# action cues: word -> primitive. Grouped by the clause they belong to (a price noun for
# "rise", a vessel noun for "exit"); the selector checks the beat's own words for that noun.
ACTION_CUES = {
    "rise": {"raised", "raise", "raising", "rose", "rising", "surge", "surged", "soared",
             "jumped", "climbed", "increased", "up"},
    "exit": {"pulled", "pull", "withdrew", "withdraw", "withdrawn", "left", "leave", "fled",
             "avoid", "avoided", "abandoned", "skipped"},
    "strike": {"fired", "firing", "fire", "attacked", "attack", "struck", "bombed", "hit",
               "hitting", "targeted", "launched"},
    "seize": {"hijacked", "hijack", "seized", "seize", "boarded", "captured"},
}
ACTION_NOUNS = {
    "rise": {"price", "prices", "rate", "rates", "cost", "costs", "premium", "premiums",
             "insurance", "insurers", "fee", "fees", "fare", "fares"},
    "exit": {"ship", "ships", "vessel", "vessels", "line", "lines", "carrier", "carriers",
             "traffic", "sailings"},
    "strike": {"missile", "missiles", "drone", "drones", "rocket", "rockets", "attack"},
}

GENERIC_TOKENS = {"docu", "unit", "marker", "landmark", "char", "fx", "flag", "topdown",
                  "single", "medallion", "plate", "ship", "horizon", "cutout", "backdrop"}
# Nouns a map with a route or a hull already shows; pasting an icon for them is duplication.
STAGED_NOUNS = {"ship", "ships", "ship's", "vessel", "vessels", "boat", "boats", "tanker",
                "tankers", "container", "containers", "merchant", "traffic", "line", "lines"}
ICON_CATEGORIES = {"air", "military", "naval", "naval_trade", "tech", "landmark", "marker",
                   "civilian", "flag"}
PLAYLIST_ERA = {"modern_geo": "modern", "modern_geo_route": "modern", "modern": "modern",
                "historical_war": "worldwar", "bible": "ancient", "ancient": "ancient",
                "medieval": "medieval"}


# --------------------------------------------------------------------------- numbers

@dataclass
class Number:
    value: float
    text: str                 # what the narration says, formatted for the screen
    unit: str                 # "%", "km", "$", "" ...
    kind: str                 # number kind for the text table
    family: str               # share | distance | money | duration | count
    t0: float
    word_index: int
    raw: str = ""
    year: str = ""            # the year the sentence gives this figure, if any


def _is_year(tok: str) -> bool:
    return bool(re.fullmatch(r"(1[89]\d\d|20\d\d|21\d\d)", tok))


def _year_in_token(tok: str) -> str:
    """The year a token carries when the token is *only* that year ("By 2024", "In 2023,").

    The TTS aligner glues a preposition to the year it introduces, so the year never arrives
    as its own token: "By 2024, Suez Canal traffic..." is one word. Read as a bare token it
    was neither a year nor a quantity, and every figure in the sentence lost the basis the
    narration had just given it (the pair printed 26,434 -> 13,213 with no 2023/2024 label).
    """
    bare = str(tok).replace(",", "").strip(".;:'\"")
    m = re.search(r"(?<!\d)(1[89]\d\d|20\d\d|21\d\d)(?!\d)", bare)
    if not m:
        return ""
    rest = (bare[:m.start()] + bare[m.end():])
    return m.group(1) if not re.search(r"\d", rest) else ""


def parse_numbers(words: list[dict]) -> list[Number]:
    """Numbers the narration *says*, with the time of the word that says them."""
    out: list[Number] = []
    i = 0
    n = len(words)
    year_ctx = ""
    while i < n:
        tok = str(words[i].get("text", "")).strip()
        low = tok.lower().strip(",.;:")
        val = None
        j = i
        raw = tok
        if re.fullmatch(r"\d[\d,]*(\.\d+)?", low):
            val = float(low.replace(",", ""))
            if _is_year(low) and val >= 1800:
                # A year is temporal context ("In 2023, ..."), not a quantity to draw - but it
                # is the label a comparison value carries, so it is remembered here.
                year_ctx = low
                i += 1
                continue
        elif low in ONES:
            val = float(ONES[low])
            # compose "twenty six" / "one hundred"
            k = i + 1
            while k < n:
                w = str(words[k].get("text", "")).lower().strip(",.;:")
                if w in ONES and val < 100:
                    val += ONES[w]
                elif w in SCALES:
                    val *= SCALES[w]
                    if val >= 1000:
                        val = float(int(val))
                else:
                    break
                k += 1
            j = k - 1
            raw = " ".join(str(words[x].get("text", "")) for x in range(i, k))
        if val is None:
            year_ctx = _year_in_token(low) or year_ctx
            i += 1
            continue
        # unit noun right after the number (skipping "of", a scale word already eaten)
        k = j + 1
        unit = ""
        kind = "count"
        family = "count"
        if k < n:
            w = str(words[k].get("text", "")).lower().strip(",.;:")
            if w in UNITS:
                kind, suffix, family = UNITS[w]
                unit = suffix
        if family == "count" and val >= 1e6 and out:
            # "ten billion dollars ... to about four billion": the second figure has no unit
            # word of its own and inherits the one its clause already established.
            prev = out[-1]
            if prev.family in ("money", "distance", "share"):
                kind, unit, family = prev.kind, prev.unit, prev.family
        text = _fmt(val, unit, family)
        out.append(Number(value=val, text=text, unit=unit, kind=kind, family=family,
                          t0=float(words[i].get("t0", 0.0)), word_index=i, raw=raw,
                          year=year_ctx))
        i = j + 1
    return out


def _fmt(v: float, unit: str, family: str) -> str:
    if family == "money":
        if v >= 1e9:
            return f"${v / 1e9:.1f}B".replace(".0B", "B")
        if v >= 1e6:
            return f"${v / 1e6:.1f}M".replace(".0M", "M")
        return f"${v:,.0f}"
    if family == "share":
        return f"{v:g}%"
    if v == int(v):
        return f"{int(v):,}{unit}" if unit not in ("%",) else f"{int(v)}{unit}"
    if abs(v) < 10:
        # A derived comparison figure (12,000 ships / "a third") must not print as 0.333333×:
        # two decimals is what a viewer can read, and the trailing zeros go.
        txt = f"{v:.2f}".rstrip("0").rstrip(".")
        return f"{txt}{unit}"
    return f"{v:,.1f}{unit}"


# --------------------------------------------------------------------------- bank icons

def _bank_index() -> dict[str, list[dict]]:
    """noun token -> the bank assets that carry it (an ambiguous noun stays ambiguous)."""
    try:
        man = json.loads(BANK_MANIFEST.read_text(encoding="utf-8"))
    except Exception:
        return {}
    idx: dict[str, list[dict]] = {}
    for a in man.get("assets") or []:
        aid = str(a.get("id") or "")
        if not aid:
            continue
        toks = {t.strip().lower() for t in aid.split("_")}
        for tok in toks:
            if len(tok) < 4 or tok in GENERIC_TOKENS or tok.isdigit():
                continue
            idx.setdefault(tok, []).append({"asset": aid, "era": a.get("era"),
                                            "category": a.get("category")})
    return idx


def find_icons(words: list[dict], index: dict[str, list[dict]], era: str | None = None,
               skip_nouns: set[str] | None = None) -> list[dict]:
    """Nouns in the segment the bank has exactly one *object* icon for, in this era.

    Three rules keep a sticker meaningful instead of decorative:
      * the noun must name an object (people and effects are not actors on the map);
      * the bank must have exactly one asset for it in this episode's era - an ambiguous
        noun ("carrier" is a WW2 carrier and an LNG carrier) is not guessed;
      * a noun the map already stages (a hull on a route) is not pasted again.
    """
    skip_nouns = skip_nouns or set()
    out = []
    seen: set[str] = set()
    for w in words:
        low = str(w.get("text", "")).lower().strip(",.;:")
        stem = low[:-1] if low.endswith("s") and len(low) > 4 else low
        if low in skip_nouns or stem in skip_nouns:
            continue
        hits = index.get(low) or index.get(stem) or []
        hits = [h for h in hits if h.get("category") in ICON_CATEGORIES
                and (era is None or h.get("era") in (era, "any"))]
        if len(hits) != 1:
            continue
        aid = hits[0]["asset"]
        if aid in seen:
            continue
        seen.add(aid)
        out.append({"asset": aid, "word": low, "t0": float(w.get("t0", 0.0)),
                    "category": hits[0].get("category")})
    return out


# --------------------------------------------------------------------------- concepts

@dataclass
class Segment:
    beat: str
    t0: float
    t1: float
    text: str
    words: list[dict] = field(default_factory=list)
    numbers: list[Number] = field(default_factory=list)
    compares: list[dict] = field(default_factory=list)
    durations: list[dict] = field(default_factory=list)
    icons: list[dict] = field(default_factory=list)
    actions: list[dict] = field(default_factory=list)

    def concepts(self) -> list[dict]:
        out: list[dict] = []
        out += [{"type": "number", "family": n.family, "value": n.value, "text": n.text,
                 "t0": round(n.t0, 3)} for n in self.numbers]
        out += [{"type": "compare", **{k: v for k, v in c.items() if k != "t0"},
                 "t0": round(c["t0"], 3)} for c in self.compares]
        out += [{"type": "duration", **{k: v for k, v in d.items() if k != "t0"},
                 "t0": round(d["t0"], 3)} for d in self.durations]
        out += [{"type": "actor", "asset": i["asset"], "word": i["word"], "t0": round(i["t0"], 3)}
                for i in self.icons]
        out += [{"type": "action", "kind": a["kind"], "word": a["word"], "t0": round(a["t0"], 3)}
                for a in self.actions]
        return out


def _find_compare(words: list[dict], numbers: list[Number],
                  prior: dict[str, Number] | None = None) -> list[dict]:
    """Comparators that the narration *says*, with the two values they relate.

    ``prior`` is the last number spoken earlier in the episode per family: when the base is
    derived from a ratio ("collapsed by half, to 13,213") and an earlier sentence already said
    the value, that spoken value is used - the viewer has heard it, and 26,434 is what the
    episode counted. The derivation is used only when nothing earlier matches it.
    """
    prior = prior or {}
    out = []
    lows = [str(w.get("text", "")).lower().strip(",.;:") for w in words]
    for i, w in enumerate(lows):
        if w == "from":
            # "from A to B": one number between "from" and "to", one after "to".
            j_to = next((k for k in range(i + 1, len(lows)) if lows[k] == "to"), None)
            if j_to is None:
                continue
            a = next((n for n in numbers if i < n.word_index < j_to), None)
            b = next((n for n in numbers if n.word_index > j_to), None)
            if a and b and a.family == b.family:
                out.append({"kind": "range", "base": a.value, "new": b.value,
                            "base_text": a.text, "new_text": b.text,
                            "family": a.family, "unit": a.unit,
                            "base_sub": a.year, "new_sub": b.year,
                            "t0": float(words[j_to].get("t0", 0.0)),
                            "consumes": [a.word_index, b.word_index]})
            continue
        factor = FACTORS.get(w)
        if not factor:
            continue
        near = next((n for n in numbers if n.word_index > i), None) or \
            next((n for n in reversed(numbers) if n.word_index < i), None)
        if near is None:
            # "a third" with no figure to divide: there is nothing to compare, and the old
            # 1× -> 0.333333× panel was a debug value on screen (and it sat on the beat's own
            # device label). The clause gets one figure instead, which is what the sentence
            # says: the fraction itself.
            inv = round(1.0 / factor) if factor > 0 else 0
            if factor < 1.0 and inv in (2, 3, 4) and abs(1.0 / inv - factor) < 1e-6:
                fac_txt = f"1/{inv}"
            else:
                fac_txt = f"{factor:.2f}".rstrip("0").rstrip(".")
            out.append({"kind": "factor", "base": 1.0, "new": factor,
                        "base_text": "", "new_text": fac_txt,
                        "family": "count", "unit": "", "t0": float(words[i].get("t0", 0.0)),
                        "consumes": [], "figure_only": True})
            continue
        base = near.value / factor if factor > 0 else near.value
        base_text = _fmt(base, near.unit, near.family)
        prev = prior.get(near.family)
        if prev is not None and base and abs(prev.value - base) / base <= 0.02:
            # The earlier sentence said this figure; use it verbatim.
            base, base_text = prev.value, prev.text
        out.append({"kind": "factor", "base": base, "new": near.value,
                    "base_text": base_text, "new_text": near.text,
                    "family": near.family, "unit": near.unit,
                    "base_sub": (prev.year if prev is not None else ""),
                    "new_sub": near.year,
                    "t0": float(words[i].get("t0", 0.0)),
                    "consumes": [near.word_index]})
    return out


def _find_durations(words: list[dict]) -> list[dict]:
    out = []
    for i, w in enumerate(words):
        low = str(w.get("text", "")).lower().strip(",.;:")
        if low not in DURATION_DAYS:
            continue
        prev = str(words[i - 1].get("text", "")).lower().strip(",.;:") if i else ""
        val = ONES.get(prev)
        if val is None:
            continue
        out.append({"days": float(val) * DURATION_DAYS[low], "text": f"{val} {low}",
                    "t0": float(words[i - 1].get("t0", 0.0))})
    return out


def _find_actions(words: list[dict]) -> list[dict]:
    lows = [str(w.get("text", "")).lower().strip(",.;:") for w in words]
    out = []
    for kind, cues in ACTION_CUES.items():
        nouns = ACTION_NOUNS.get(kind) or set()
        for i, w in enumerate(lows):
            if w not in cues:
                continue
            # the action belongs to a clause: a cue word is accepted when its own beat has one
            # of the action's nouns (prices for a rise, vessels for an exit, missiles for a
            # strike). That is what makes "raised" a price rise and not a road.
            if nouns and not (set(lows) & nouns):
                continue
            out.append({"kind": kind, "word": w, "t0": float(words[i].get("t0", 0.0))})
            break
    return out


def segment_words(timing: dict, i: int) -> list[dict]:
    """The words spoken inside beat ``i`` (absolute t0 kept)."""
    t0 = float(timing["beat_starts"][i])
    t1 = float(timing["beat_ends"][i])
    return [w for w in (timing.get("words") or [])
            if t0 - 1e-6 <= float(w.get("t0", 0.0)) <= t1 + 1e-6]


# --------------------------------------------------------------------------- planning

LAYOUT_DEFAULT = {
    # Layout only (where a selected element sits), not a quality threshold.
    "compare_dy_px": 120, "compare_air_px": 18, "compare_chevron_px": 22,
    "compare_rule_px": 3, "compare_rule_gap_px": 16, "compare_max_w_px": 860,
    "duration_dy_px": 150, "duration_rule_w_px": 280, "duration_rule_px": 3,
    "duration_tick_px": 10, "duration_text_gap_px": 18, "number_row_px": 44,
    "sticker_px": 190, "sticker_dy_px": 0, "marker_px": 70,
}


def _layout(tokens: dict | None) -> dict:
    lay = dict(LAYOUT_DEFAULT)
    lay.update((((tokens or {}).get("narration_visual") or {}).get("layout") or {}))
    return lay


def _beat_subject(scene_beat: dict) -> list[float] | None:
    box = scene_beat.get("focus_bbox")
    if box and len(box) == 4:
        return [(float(box[0]) + float(box[2])) / 2, (float(box[1]) + float(box[3])) / 2]
    for ev in scene_beat.get("events") or []:
        b = ev.get("bbox")
        if b and len(b) == 4:
            return [(float(b[0]) + float(b[2])) / 2, (float(b[1]) + float(b[3])) / 2]
    return None


def _has_op(ops: list[dict], name: str, **match) -> int | None:
    for i, op in enumerate(ops):
        if op.get("op") != name:
            continue
        if all(op.get(k) == v for k, v in match.items()):
            return i
    return None


def _bind_number(ops: list[dict], num: Number, timing: dict, i: int) -> dict | None:
    """An existing number op that already shows this spoken value -> re-time it to the word."""
    t0, t1 = float(timing["beat_starts"][i]), float(timing["beat_ends"][i])
    dur = max(1e-6, t1 - t0)
    for op in ops:
        if op.get("op") != "number":
            continue
        txt = str(op.get("text", ""))
        digits = re.sub(r"[^\d.]", "", txt)
        if not digits:
            continue
        try:
            if abs(float(digits) - num.value) > 1e-6 and not (
                    num.family == "money" and abs(float(digits) * 1e9 - num.value) < 1.0):
                continue
        except ValueError:
            continue
        want = max(0.0, min(0.98, (num.t0 - t0) / dur))
        return {"op_index": ops.index(op), "text": txt, "from_at_frac": op.get("at_frac"),
                "to_at_frac": round(want, 4), "word_t0": round(num.t0, 3)}
    return None


def _spec_brings_new(ops: list[dict]) -> bool:
    """True when the beat's own ops already put something new or changing in its window.

    Only ops that change the screen *inside* the beat count: a route that draws on, a label
    that arrives late, a number/measure that pops, a ring, a strike, a unit, an effect. A static
    route carry-over does not.
    """
    for op in ops:
        kind = op.get("op")
        if kind == "route" and (op.get("draw") or [0, 0])[1] > 0:
            return True
        if kind == "route" and op.get("ship"):
            return True
        if kind == "route" and op.get("red_after") is not None:
            return True
        if kind == "label" and op.get("after_frac") is not None:
            return True
        if kind in ("ring", "dot", "unit", "fx", "strikes", "measure", "ship"):
            return True
        if kind == "number" and op.get("at_frac") is not None:
            return True
    return False


def plan(spec: dict, scene: dict, timing: dict, tokens: dict | None = None) -> dict[str, Any]:
    """Classify every narration segment and map its concepts to drawable ops."""
    lay = _layout(tokens)
    bank = _bank_index()
    scene_by_id = {b.get("beat_id"): b for b in scene.get("beats") or []}
    doc: dict[str, Any] = {"schema": "flipcut.narr_visual/1.0", "segments": [],
                           "counts": {}, "unmeasured": {"reference_distribution": True}}
    per_beat: dict[str, list[dict]] = {}
    suppress: dict[str, list[int]] = {}
    era = PLAYLIST_ERA.get(str(spec.get("playlist") or "modern_geo"))
    spoken: dict[str, Number] = {}      # family -> last number the narration said
    for i, b in enumerate(spec.get("beats") or []):
        bid = str(b.get("id"))
        words = segment_words(timing, i)
        t0, t1 = float(timing["beat_starts"][i]), float(timing["beat_ends"][i])
        text = str(b.get("narration") or "")
        ops = list(b.get("ops") or [])
        seg = Segment(beat=bid, t0=t0, t1=t1, text=text, words=words)
        seg.numbers = parse_numbers(words)
        # A number is a visual when it carries a unit/scale or is a big count (>= 1e3): a bare
        # "one" or "2023" is grammar, not a quantity the viewer must read.
        seg.numbers = [n for n in seg.numbers
                       if n.family != "count" or n.value >= 1000 or n.unit in ("%", "km", "$")]
        seg.durations = _find_durations(words)
        dur_words = {n.word_index for d in seg.durations
                     for n in seg.numbers if abs(n.t0 - d["t0"]) < 1e-6}
        # a number that is a period ("two weeks") is drawn by the timeline, not as a figure
        seg.numbers = [n for n in seg.numbers if n.word_index not in dur_words]
        seg.compares = _find_compare(words, seg.numbers, prior=spoken)
        seg.icons = find_icons(words, bank, era=era, skip_nouns=STAGED_NOUNS)
        seg.actions = _find_actions(words)
        # An icon the beat already draws (a ship on the map, a bank unit planted by an op, a
        # missile cluster) is not re-pasted: the rule adds the concept's visual only where the
        # screen has none.
        drawn_assets = set()
        for op in ops:
            for key in ("asset", "ship"):
                if isinstance(op.get(key), str):
                    drawn_assets.add(op[key])
            for a in op.get("assets") or []:
                if isinstance(a, str):
                    drawn_assets.add(a)
        staged_ship = any(op.get("op") in ("route", "ship") for op in ops)
        washed = {str(op.get("country") or "").lower() for op in ops if op.get("op") == "wash"}
        # A beat may name the point its narration visuals sit on (``narr_anchor``): the
        # narration's own subject can sit where the beat already draws a device (panama p04:
        # the Gatun Lake magnifier chip) and the figure then lands on top of it.
        subject = b.get("narr_anchor") or _beat_subject(scene_by_id.get(bid) or {})
        out_ops: list[dict] = []
        retime: list[dict] = []
        acts = {a["kind"]: a for a in seg.actions}
        consumed: set[int] = set()
        for cmp_ in seg.compares:
            consumed |= set(cmp_.get("consumes") or [])
        # 1) comparisons first: the pair carries both values, so those values are not
        #    also drawn as free-standing figures (the screen would show each number twice).
        for cmp_ in seg.compares:
            if cmp_.get("figure_only"):
                # A factor with nothing to divide ("a third"): no base figure is invented, so the
                # pair carries the factor itself (1x -> 1/3x) and the clause still has a read.
                # The old 0.333333x was a debug value, and it sat on the beat's own device label
                # (panama p04, the Gatun Lake chip) - the beat's ``narr_anchor`` moves it clear.
                inv = round(1.0 / float(cmp_["new"])) if float(cmp_["new"]) > 0 else 0
                if 0 < float(cmp_["new"]) < 1.0 and inv in (2, 3, 4):
                    cmp_["new_text"] = f"1/{inv}×"
                out_ops.append({"op": "compare", "t0": round(cmp_["t0"], 3),
                                "base": 1.0, "new": round(float(cmp_["new"]), 3),
                                "base_text": "1×", "new_text": cmp_["new_text"],
                                "base_sub": "", "new_sub": "", "unit": "", "family": "count",
                                "ramp_s": round(max(0.4, 0.55 * max(0.1, t1 - cmp_["t0"])), 3),
                                "at": subject,
                                "why": "spoken fraction; pair with an implied base 1x"})
                continue
            out_ops.append({"op": "compare", "t0": round(cmp_["t0"], 3),
                            "base": round(float(cmp_["base"]), 3), "new": round(float(cmp_["new"]), 3),
                            "base_text": cmp_["base_text"], "new_text": cmp_["new_text"],
                            # The basis each figure was spoken under ("26,434 (2023) ->
                            # 13,213 (2024)"). The renderer prints it as the pair's small
                            # top label; when the sentence gives no year the key is empty
                            # and the panel simply has no label - nothing is invented here.
                            "base_sub": cmp_.get("base_sub") or "",
                            "new_sub": cmp_.get("new_sub") or "",
                            "unit": cmp_.get("unit") or "", "family": cmp_["family"],
                            "ramp_s": round(max(0.4, 0.55 * max(0.1, t1 - cmp_["t0"])), 3),
                            "at": subject, "why": "comparison spoken; editorial pair (R-NARR-VIS-3)"})
            for op in ops:            # absorb a spec number op showing the same value
                if op.get("op") != "number":
                    continue
                digits = re.sub(r"[^\d.]", "", str(op.get("text", "")))
                if digits and digits.lstrip("0") and digits in cmp_["new_text"].replace(",", ""):
                    idx = ops.index(op)
                    if idx not in suppress.setdefault(bid, []):
                        suppress[bid].append(idx)
        # 2) figures: bind to an op that already shows the value (re-timed to its word), else
        #    place one where the beat's subject is.
        row = 0
        for num in seg.numbers:
            if num.word_index in consumed:
                continue
            bound = _bind_number(ops, num, timing, i)
            if bound:
                retime.append(bound)
                continue
            out_ops.append({"op": "number", "t0": round(num.t0, 3), "text": num.text,
                            "type": num.kind, "at": subject, "dx": 0,
                            "dy": int(lay["compare_dy_px"]) + row * int(lay["number_row_px"]),
                            "why": f"spoken {num.raw}"})
            row += 1
        for dur in seg.durations:
            out_ops.append({"op": "duration", "t0": round(dur["t0"], 3), "days": dur["days"],
                            "text": dur["text"], "at": subject,
                            "ramp_s": round(max(0.5, 0.6 * max(0.1, t1 - dur["t0"])), 3),
                            "why": "a period spoken, set as a timeline (R-NARR-VIS-3)"})
        for ic in seg.icons:
            if ic["asset"] in drawn_assets:
                continue
            if staged_ship and ic.get("category") in ("naval", "naval_trade"):
                continue          # the map already carries a hull for this clause
            if ic.get("category") == "flag" and ic["word"] in washed:
                continue          # the territory is already washed on the map
            if any(ic["asset"] == str(op.get("asset")) for op in out_ops):
                continue
            out_ops.append({"op": "sticker", "t0": round(ic["t0"], 3), "asset": ic["asset"],
                            "at": subject, "ramp_s": 0.3,
                            "why": f"the narration names {ic['word']}"})
        for kind, act in acts.items():
            if kind in ("strike", "seize") and any(op.get("op") == "strikes" for op in ops):
                continue          # the beat already stages the strike as an attack display
            out_ops.append({"op": "marker", "t0": round(act["t0"], 3), "kind": kind,
                            "at": subject, "ramp_s": round(max(0.35, 0.4 * max(0.1, t1 - act["t0"])), 3),
                            "why": f"the narration says '{act['word']}'"})
        # R-NARR-VIS-4: a segment with nothing new gets a pulse at its own subject, so no
        # segment is a sentence over a still picture.
        has_new = bool(out_ops) or bool(retime) or _spec_brings_new(ops)
        if not has_new and subject is not None:
            out_ops.append({"op": "marker", "t0": round(t0 + 0.02 * (t1 - t0), 3),
                            "kind": "focus", "at": subject,
                            "why": "no other new visual in this segment (R-NARR-VIS-4)"})
        for num in seg.numbers:
            if num.word_index not in consumed:
                spoken[num.family] = num
        if out_ops:
            per_beat[bid] = out_ops
        doc["segments"].append({
            "beat": bid, "t0": round(t0, 3), "t1": round(t1, 3), "text": text,
            "concepts": seg.concepts(),
            "ops": out_ops, "retime": retime, "suppress": suppress.get(bid, []),
            "new_visual": bool(out_ops or retime or has_new),
            "new_visual_source": ("selector" if (out_ops or retime) else
                                  ("spec" if has_new else "none")),
        })
    doc["counts"] = {
        "segments": len(doc["segments"]),
        "segments_with_new_visual": sum(1 for s in doc["segments"] if s["new_visual"]),
        "ops": sum(len(v) for v in per_beat.values()),
        "numbers_retimed": sum(len(s["retime"]) for s in doc["segments"]),
    }
    doc["by_beat"] = per_beat
    doc["suppress"] = suppress
    doc["retime"] = [{"beat": s["beat"], **r} for s in doc["segments"] for r in s["retime"]]
    return doc


def apply_retime(spec: dict, doc: dict[str, Any]) -> dict[str, Any]:
    """Write the selector's word-timed at_frac values back onto the beat ops.

    Only the *timing* of an existing op changes; its text, anchor and offsets are the script's.
    """
    beats = {str(b.get("id")): b for b in spec.get("beats") or []}
    n = 0
    for row in doc.get("retime") or []:
        b = beats.get(row["beat"])
        if not b:
            continue
        ops = b.get("ops") or []
        idx = int(row["op_index"])
        if 0 <= idx < len(ops):
            ops[idx]["at_frac"] = float(row["to_at_frac"])
            ops[idx]["_narr_retimed_from"] = row.get("from_at_frac")
            n += 1
    return doc


def main(argv=None) -> int:
    import argparse
    import yaml
    import episode_render as ER           # local, to reuse the spec/timing loaders
    from pathlib import Path as P
    ap = argparse.ArgumentParser(description="Classify an episode's narration into visuals.")
    ap.add_argument("--spec", type=P, required=True)
    ap.add_argument("--work-dir", type=P, default=None)
    ap.add_argument("--out-json", type=P, default=None)
    args = ap.parse_args(argv)
    spec = ER.load_spec(args.spec) if hasattr(ER, "load_spec") else yaml.safe_load(args.spec.read_text())
    timing = ER.load_timing(spec, args.work_dir or (P("out") / "work" / str(spec["id"])))
    scene = ER.staging_spec(spec, timing)
    import style_system as SS
    doc = plan(spec, scene, timing, SS.load())
    txt = json.dumps(doc, ensure_ascii=False, indent=1)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
