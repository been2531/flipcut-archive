"""autodirect — the story compiler pass between `story_v2.json` and the renderer.

The bot writes beats, captions and devices. Four things kept slipping through
by hand and every episode paid for them again (Darién Gap full render,
2026-11-17), so they are fixed here, generically, on the timed story:

  SUBJECT_COVER  every caption window has a subject device on screen. A cue
                 the eye reads over a bare map (`Pan-American Highway` at
                 12.4-13.1 s: the route only started at 13.1 s) is repaired
                 by, in order: pulling a later device of the same beat forward
                 to the cue, copying the episode's nearest route when the cue
                 names a line (highway / road / cable / pipeline / front ...),
                 filling a region the cue names, or carrying the episode's
                 subject fill.
  GAP_CARRY      the breath between two beats keeps the last highlight
                 instead of dropping to a bare plate (the LAYER_MIN fails at
                 17.0 s and 30.0 s were exactly that).
  NUMBER_CONTEXT a number / magnitude device (`BILLIONS`) carries a unit and
                 a subject line derived from its own sentence.
  (line width, caption opacity and crowd spacing are enforced in comp itself,
  so an uncompiled story obeys them too.)

Everything added is marked `"auto": "<rule>"` and listed in
`story["_autodirect"]`, so the QC report says what the compiler did. A story can
opt out with `"autodirect": false` (or per rule: `"autodirect": {"cover": false}`).
"""
from __future__ import annotations

import copy
import json
import math
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# devices that show *what the line is about*. `display` (WHY?), `quote` and
# `flash` are type or exposure, not a subject on the map.
SUBJECT_KINDS = {"route", "measure", "danger", "label", "capital", "number", "chip",
                 "prop", "crowd", "blast", "hex_badge", "flag_card", "inset", "game_ui",
                 "archive", "wordmark", "eyes", "pulse", "gauge", "medallion",
                 "compare", "card", "pipeline",
                 "border", "split", "rider", "beacon", "magnifier", "thumb", "emblem"}
CARRY_KINDS = ("route", "pipeline", "measure", "danger", "prop", "crowd", "pulse",
               "border", "split", "rider", "beacon", "magnifier", "thumb", "emblem")
LINE_WORDS = {"highway", "highways", "road", "roads", "route", "routes", "cable",
              "cables", "pipeline", "pipelines", "railway", "railways", "rail",
              "canal", "front", "frontline", "trail", "corridor", "lane", "lanes",
              "path", "border", "line"}
COVER_MIN = 0.75          # share of a caption window that must show a subject
STEP = 0.1                # compile-time sampling (s)
AUTO_FILL_COL = "#F5B83D"
AUTO_FILL_ALPHA = 0.50

MAGNITUDE = {"hundred", "hundreds", "thousand", "thousands", "million", "millions",
             "billion", "billions", "trillion", "trillions", "dozens", "half"}
CURRENCY = {"dollar": "$", "dollars": "$", "usd": "$", "euro": "€", "euros": "€",
            "pound": "£", "pounds": "£", "yen": "¥", "yuan": "¥"}
UNIT_WORDS = {"km", "kilometres", "kilometers", "kilometre", "kilometer", "miles", "mile",
              "m", "metres", "meters", "kg", "tons", "tonnes", "barrels", "people",
              "migrants", "years", "year", "days", "hours", "ships", "soldiers",
              "troops", "deaths", "dead", "km²", "%", "percent"}
SUBJECT_VERB = re.compile(r"\b(runs?|ran|is|are|was|were|costs?|cost|reach(?:ed|es)?|hits?|"
                          r"tops?|totals?|came|comes|adds?|exceeds?|grew|grows)\b", re.I)


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _words(s):
    return re.findall(r"[a-z0-9$€£%²,.]+", _norm(s))


def number_like(text):
    toks = [w.strip(",.") for w in _words(text)]
    return any(re.fullmatch(r"[$€£]?\d[\d,.]*[%kmb]?", w) for w in toks) or \
        any(w in MAGNITUDE for w in toks) or "%" in str(text)


def has_unit(text):
    """A number device names what it counts (`30,000 km`, `$ BILLIONS`, `40%`)."""
    s = str(text)
    if any(c in s for c in "$€£¥%"):
        return True
    toks = [w.strip(",.") for w in _words(s)]
    rest = [w for w in toks if not re.fullmatch(r"\d[\d,.]*", w) and w not in MAGNITUDE]
    return bool(rest)


def is_year(text):
    return bool(re.fullmatch(r"\s*(1[0-9]|20)\d\d\s*", str(text)))


def number_ok(ov):
    if ov.get("kind") not in ("display", "wordmark", "number", "chip"):
        return True
    t = ov.get("text") or ""
    if not number_like(t) or is_year(t):
        # a bare year is a date, which is its own unit
        return True
    return bool(ov.get("sub") or ov.get("count") or has_unit(t))


# ----------------------------------------------------------------- windows
def _fill_window(f, tb):
    f0 = tb["t0"] + float(f.get("a", 0))
    f1 = tb["t0"] + float(f.get("b", (tb["t1"] - tb["t0"]) + 0.6)) \
        if f.get("b") is not None else tb["t0"] + (tb["t1"] - tb["t0"]) + 0.6
    return f0, f1


def windows(story, tl):
    """Absolute (a, b) of every subject device and fill, as the renderer times them."""
    import comp
    out = []
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        for ov in b.get("overlays") or []:
            if ov.get("kind") not in SUBJECT_KINDS:
                continue
            a, z = comp._frames_of(ov, tb)
            if z is None:
                z = a + 8.0
            out.append({"a": a, "b": z, "kind": ov["kind"], "obj": ov, "beat": bi})
        for f in (b.get("plate") or {}).get("fills") or []:
            a, z = _fill_window(f, tb)
            out.append({"a": a, "b": z, "kind": "fill", "obj": f, "beat": bi})
    return out


def _visible(w, t):
    return w["a"] + 0.08 <= t <= w["b"] - 0.09


def coverage(story, tl, t0, t1, wins=None):
    wins = windows(story, tl) if wins is None else wins
    n = max(1, int(round((t1 - t0) / STEP)))
    hit = 0
    for i in range(n):
        t = t0 + (i + 0.5) * (t1 - t0) / n
        if any(_visible(w, t) for w in wins):
            hit += 1
    return hit / n


# ----------------------------------------------------------------- vocab
_NE_NAMES = None


def _ne_names():
    global _NE_NAMES
    if _NE_NAMES is not None:
        return _NE_NAMES
    cache = ROOT / "cache" / "ne_admin_names.json"
    try:
        _NE_NAMES = json.loads(cache.read_text())
        return _NE_NAMES
    except Exception:                                             # noqa: BLE001
        pass
    names = []
    try:
        import shapefile
        import gv2
        r = shapefile.Reader(gv2.NE_ADM0)
        fields = [f[0] for f in r.fields[1:]]
        for rec in r.iterRecords():
            d = dict(zip(fields, rec))
            n = str(d.get("ADMIN") or "").strip()
            if n:
                names.append(n)
    except Exception:                                             # noqa: BLE001
        names = []
    _NE_NAMES = sorted(set(names))
    try:
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(json.dumps(_NE_NAMES))
    except Exception:                                             # noqa: BLE001
        pass
    return _NE_NAMES


def vocab(story):
    """alias (normalised) -> region key, longest alias first."""
    regs = set(story.get("subjects") or [])
    for b in story["beats"]:
        for f in (b.get("plate") or {}).get("fills") or []:
            if isinstance(f.get("region"), str):
                regs.add(f["region"])
        for ov in b.get("overlays") or []:
            if isinstance(ov.get("region"), str):
                regs.add(ov["region"])
    al = {}
    for r in regs:
        al[_norm(r)] = r
        if "|" in r:
            al.setdefault(_norm(r.split("|", 1)[1]), r)
    for n in _ne_names():
        al.setdefault(_norm(n), n)
    for k in list(al):                 # "darien gap" -> "darien" (keep both)
        if k.endswith(" gap"):
            al.setdefault(k[:-4], al[k])
    return sorted(al.items(), key=lambda kv: -len(kv[0]))


def named_regions(text, voc):
    s = " " + re.sub(r"[^a-z0-9 ]", " ", _norm(text)) + " "
    found = []
    for alias, reg in voc:
        if len(alias) < 4:
            continue
        if f" {alias} " in s:
            if reg not in found:
                found.append(reg)
            s = s.replace(f" {alias} ", " # ")
    return found


def names_line(text):
    return any(w.strip(",.") in LINE_WORDS for w in _words(text))


# ----------------------------------------------------------------- helpers
def _beat_of(tl, t):
    bi = 0
    for i, tb in enumerate(tl["beats"]):
        if tb["t0"] - 1e-6 <= t:
            bi = i
    return bi


def _fill_col(story, region):
    for b in story["beats"]:
        for f in (b.get("plate") or {}).get("fills") or []:
            if f.get("region") == region and f.get("col"):
                return f["col"], float(f.get("alpha", AUTO_FILL_ALPHA))
    return AUTO_FILL_COL, AUTO_FILL_ALPHA


def _add_fill(story, tl, region, a_abs, b_abs, why, rule):
    bi = _beat_of(tl, a_abs)
    tb = tl["beats"][bi]
    col, al = _fill_col(story, region)
    f = {"region": region, "col": col, "alpha": min(al, 0.62),
         "a": round(a_abs - tb["t0"], 3), "b": round(b_abs - tb["t0"], 3),
         "wipe": 0.40, "ease": 0.40,      # a fill wipes in; a pop fails FILL_EASE
         "why": why, "auto": rule}
    story["beats"][bi].setdefault("plate", {}).setdefault("fills", []).append(f)
    return f


def _primary_subject(story):
    subs = story.get("subjects") or []
    for s in subs:
        if "|" in s:
            return s
    return subs[0] if subs else None


def _nearest_route(story, tl, t):
    best, bd = None, 1e9
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "route" or ov.get("auto"):
                continue
            d = abs(tb["t0"] + float(ov.get("a", 0)) - t)
            if d < bd:
                best, bd = ov, d
    return best


def _events(story, tl):
    """Every moment the frame's content changes (the EVENT_GAP list)."""
    ev = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("a") is not None and float(ov["a"]) >= -1:
                ev.append(tb["t0"] + float(ov["a"]))
        for f in (b.get("plate") or {}).get("fills") or []:
            if float(f.get("a", 0)) >= -1:
                ev.append(tb["t0"] + float(f.get("a", 0)))
        for m in (b.get("cam") or {}).get("moves") or []:
            if float(m[0]) > 0:
                ev.append(tb["t0"] + float(m[0]))
        if b.get("plate", {}).get("state") not in (None, "sat"):
            ev.append(tb["t0"])
    return sorted(set(round(e, 2) for e in ev if e >= 0))


def pass_event_gap(story, tl, log, limit=2.40, rounds=8):
    """No stretch longer than `limit` without something entering the frame.

    EVENT_GAP was story-level: dingo ran 4.12 s (17.9 s) and chile 3.34 s
    (8.9 s) with the caption talking over a still picture. A name stepping onto
    the map is the device the reference uses for exactly these breaths, so a
    long gap gets its beat's own region name as a short tag, placed where the
    caption is not.
    """
    total = float(tl["total"])
    for _ in range(rounds):
        ev = _events(story, tl)
        gaps = [(round(ev[i + 1] - ev[i], 2), ev[i]) for i in range(len(ev) - 1)]
        big = [g for g in gaps if g[0] > limit]
        if not big:
            return
        fixed = 0
        for glen, t0 in sorted(big, reverse=True):
            at = t0 + glen * 0.55
            if at > total - 0.4:
                continue
            bi = _beat_of(tl, at)
            b = story["beats"][bi]
            reg = None
            for ov in b.get("overlays") or []:
                if ov.get("region"):
                    reg = ov["region"].split("|")[-1] if isinstance(ov["region"], str) else None
                    if reg:
                        break
            if not reg:
                reg = _primary_subject(story)
            if not reg:
                continue
            tb = tl["beats"][bi]
            a = round(max(0.0, at - tb["t0"]), 3)
            z = round(min(a + 1.7, total - 0.05 - tb["t0"]), 3)
            if z - a < 0.8:
                continue
            # a second tag is fine when it lands in a different breath; only a
            # tag that already covers this moment is the same device twice
            if any(ov.get("auto", "").startswith("event:")
                   and not (float(ov.get("b") or 0) < a or float(ov.get("a") or 0) > z)
                   for ov in b.get("overlays") or []):
                continue
            b.setdefault("overlays", []).append(
                {"kind": "label", "text": reg, "fs": 0.5, "pos": [0.22, 0.44],
                 "a": a, "b": z, "auto": "event:tag", "col": [255, 255, 255],
                 "shadow": True})
            log.append({"rule": "event:tag", "beat": b.get("id"), "text": reg,
                        "at": round(tb["t0"] + a, 2), "gap": glen})
            fixed += 1
        if not fixed:
            return


# names on one frame: 지형 + 핵심 지명 1-2개
MAX_NAMES = 2
DENSITY_CROWD_S = 0.50      # a crowd shorter than this is a handoff, not a crowd


def pass_density(story, tl, log):
    """One reading, at most two names.

    2026-11-19 (user direction): the frame is a map with a highlight and one or
    two names on it, not a labelled atlas. The Europe hook carried France,
    Germany, Belgium *and* Spain at once, and the bridge shot wrote two town
    names plus `THE BRIDGE` — every extra word is a thing the eye has to sort
    before it reaches the border the shot is about.

    For each beat's window the names are ranked:

      * a name of a region the episode is about (comp.subjects_of) — the subject
        itself, +6
      * a free feature with no region (a river, a strait, a bridge, an ocean) —
        the beat's own subject in most shots, +3
      * any other country/region the shot merely passes over — +1
      * a capital — -2 (a dot and a name for a town nobody is talking about is
        the first thing to go)

    The best two stay; the rest are culled for their whole window. A reading
    (number / display / chip / wordmark) is not a name and is never counted.
    """
    try:
        import comp
    except Exception as e:                                        # noqa: BLE001
        log.append({"rule": "density:skipped", "why": str(e)[:120]})
        return
    try:
        subjects = {str(x).split("|")[-1].lower() for x in (comp.subjects_of(story) or [])}
    except Exception:                                             # noqa: BLE001
        subjects = set()
    culled = 0
    for bi, (b, tb) in enumerate(zip(story.get("beats") or [], tl.get("beats") or [])):
        # a reading already names its subject: `620 km / BELGIUM` over a second
        # `BELGIUM` label is the same word twice on one frame
        named = set()
        for ov in b.get("overlays") or []:
            if ov.get("_culled"):
                continue
            if ov.get("kind") in ("number", "display", "chip", "wordmark"):
                for key in ("sub", "sub2"):
                    v = " ".join(str(ov.get(key) or "").split()).lower()
                    if v:
                        named.add(v)
        names = []
        for i, ov in enumerate(b.get("overlays") or []):
            if ov.get("kind") not in ("label", "capital") or ov.get("_culled"):
                continue
            reg = str(ov.get("region") or "")
            last = reg.split("|")[-1] if reg else ""
            txt = " ".join(str(ov.get("text") or "").split())
            if not txt:
                continue
            score = 0
            if last and last.lower() in subjects:
                score += 6
            elif reg:
                score += 1
            else:
                score += 3
            if txt.lower() in subjects:
                score += 2
            if ov.get("kind") == "capital":
                score -= 2
            if txt.lower() in named:
                ov["_culled"] = True
                culled += 1
                log.append({"rule": "density:reading_names_it", "beat": b.get("id"),
                            "text": txt})
                continue
            a = tb["t0"] + float(ov.get("a") or 0)
            z = tb["t0"] + float(ov.get("b") if ov.get("b") is not None
                                 else (tb["t1"] - tb["t0"]))
            names.append((score, -a, i, ov, txt, a, z))
        if len(names) <= MAX_NAMES:
            continue
        names.sort(reverse=True)
        # The cap is per *frame*, not per beat: three names that never share a
        # frame are three readable shots, not a crowded one. (The old pass cut
        # everything past the best two of the beat, so `Switzerland` — alone on
        # screen in its own part of the beat — lost its name.) The weakest name
        # present at a crowded moment goes for its whole life, never for part
        # of it: a name that drops out and returns is a flicker, not a cut.
        def _crowd_s(alive, t):
            """How long the crowd around t lasts (a 0.1 s scan each way)."""
            if len([n for n in alive if n[5] - 1e-6 <= t <= n[6]]) <= MAX_NAMES:
                return 0.0
            lo = t
            while lo > min(n[5] for n in alive) and \
                    len([n for n in alive if n[5] - 1e-6 <= lo - 0.1 <= n[6]]) > MAX_NAMES:
                lo -= 0.1
            hi = t
            while hi < max(n[6] for n in alive) and \
                    len([n for n in alive if n[5] - 1e-6 <= hi + 0.1 <= n[6]]) > MAX_NAMES:
                hi += 0.1
            return hi - lo

        alive = list(names)
        changed = True
        while changed and len(alive) > MAX_NAMES:
            changed = False
            ts = sorted({round(n[5], 3) for n in alive} | {round(n[6], 3) for n in alive})
            for t in ts:
                act = [n for n in alive if n[5] - 1e-6 <= t <= n[6]]
                if len(act) <= MAX_NAMES:
                    continue
                # 2026-11-19: a third name that is only handing over (a tenth of a
                # second of overlap between `Belgium` and `Switzerland`/`Germany`)
                # is not a crowded frame — dropping it culled the name for its
                # whole window, so `Belgium is close behind` played unlabelled and
                # `Germany` never appeared under `Germany? Spain?`.
                if _crowd_s(alive, t) < DENSITY_CROWD_S:
                    continue
                act.sort(key=lambda n: (n[0], n[1]))     # weakest first
                for n in act:
                    # a name carried from the previous frame (a hold) keeps its
                    # seat: dropping it mid-life is a flicker, not a simplification
                    if n[3].get("enter") == "hold" or n[3].get("persist"):
                        continue
                    n[3]["_culled"] = True
                    alive.remove(n)
                    culled += 1
                    log.append({"rule": "density:name", "beat": b.get("id"), "text": n[4],
                                "score": n[0], "at": round(t, 2),
                                "kept": [m[4] for m in alive if m[5] <= t <= m[6]]})
                    changed = True
                    break
    log.append({"rule": "density", "names_culled": culled, "max_names": MAX_NAMES})


def pass_header_dedupe(story, tl, log):
    """A header that only repeats the map is not a reading — it is a second label.

    2026-11-19 (user, 16:10 and 17:46): the top of the frame carried `623 km /
    SPAIN` while the Pyrenees line already measured `623 km` and the map already
    wrote `Spain` on Spain, and `620 km / BELGIUM` sat above a `Belgium` that was
    on the same frame. A reading earns its place at the top by saying something
    the map does not — a year it cannot know (`1900 / THE ARBITRATION`), a
    distance off the frame (`7,080 km TO PARIS`), a claim about a shape that
    carries no number (`730 km / THE LONGEST BORDER`).

    A top-band reading is a duplicate when its kicker names a place the beat
    already names on the map (a `label` / `capital` of that region, or a fill of
    it), or when it has no kicker and its figure is already measured on a line.
    Both halves are checked: `730 km` twice with a kicker that says `THE LONGEST
    BORDER` is a fact, not a duplicate.
    """
    culled = 0
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        names, regions, figures = set(), set(), set()
        for ov in b.get("overlays") or []:
            if ov.get("_culled"):
                continue
            kind = ov.get("kind")
            txt = _norm(" ".join(str(ov.get("text") or "").split()))
            if kind in ("label", "capital") and txt:
                names.add(txt)
                reg = str(ov.get("region") or "")
                if reg:
                    regions.add(_norm(reg.split("|")[-1]))
            elif kind == "measure" and txt:
                figures.add(txt)
        for f in (b.get("plate") or {}).get("fills") or []:
            if f.get("region"):
                regions.add(_norm(str(f["region"]).split("|")[-1]))
        for ov in b.get("overlays") or []:
            if ov.get("_culled") or ov.get("kind") not in ("number", "chip"):
                continue
            pos = ov.get("pos") or [0.5, 1.0]
            try:
                if float(pos[1]) >= 0.34:          # not the top band: not a header
                    continue
            except (TypeError, ValueError, IndexError):
                continue
            txt = _norm(" ".join(str(ov.get("text") or "").split()))
            sub = _norm(" ".join(str(ov.get("sub") or "").split()))
            known_name = bool(sub) and (sub in names or sub in regions)
            bare_figure = bool(txt) and txt in figures and not sub
            measured = bool(txt) and txt in figures
            if not (known_name or bare_figure or measured):
                continue
            if measured and not known_name and sub:
                # 2026-11-19 (user, 19:20): a figure the line already measures
                # does not get a second, bigger copy at the top — even when its
                # kicker is a fact. `730 km / THE LONGEST BORDER` sat over a
                # 730 km line and read as two different numbers fighting. The
                # fact survives as a chip (`THE LONGEST BORDER`) and the figure
                # stays on the line, where it measures something.
                ov["kind"] = "chip"
                ov["text"] = str(ov.get("sub") or "")
                # a kicker's own size, not the figure's: `THE LONGEST BORDER`
                # at 0.052 H is 1350 px wide
                ov["size_h"] = 0.028
                ov.pop("sub", None)
                ov.pop("count", None)
                ov.pop("fmt", None)
                ov.pop("unit", None)
                log.append({"rule": "header:fact", "beat": b.get("id"),
                            "text": str(ov.get("text") or ""),
                            "why": "the line already measures the figure; the kicker keeps the fact"})
                continue
            ov["_culled"] = True
            culled += 1
            log.append({"rule": "header:duplicate", "beat": b.get("id"),
                        "text": " / ".join(x for x in (str(ov.get("text") or ""),
                                                      str(ov.get("sub") or "")) if x),
                        "why": "the map already names it" if known_name else "the line already measures it"})
    if culled:
        log.append({"rule": "header", "culled": culled})


def pass_label_dedupe(story, tl, log):
    """One name, one frame: no frame shows the same word (or the same place twice).

    2026-11-19 (france_brazil strip): the previous rule only called two names a
    duplicate when their *boxes* also overlapped, so `Guyane française` (32.7-
    34.2 s and 33.8-38.2 s) and `France` (61.7-63.2 s and 62.9-64.4 s) were
    printed twice on the same frame from two different seats, and `620 km
    BELGIUM` ran under a second `Belgium` label. A viewer reads that as a
    mistake wherever the boxes are, so two names clash when

      * they write the same word, or
      * they name the same atlas region while one of them is a compiler addition
        (a number's `sub` counts: `620 km / BELGIUM` already names Belgium).

    The later copy gives way: it starts where the earlier one ends (+0.12 s) when
    that still leaves it readable, else the earlier one is cut short before it,
    else it is dropped. A copy of the same word that comes back after a breath in
    the same beat is merged into the one already up instead of flickering.
    """
    import labels_v2
    items = []
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        for ov in b.get("overlays") or []:
            if ov.get("kind") not in ("label", "capital", "number", "chip"):
                continue
            txt = " ".join(str(ov.get("text") or "").split())
            if not txt:
                continue
            a = tb["t0"] + float(ov.get("a") or 0)
            z = tb["t0"] + float(ov.get("b") if ov.get("b") is not None
                                 else (tb["t1"] - tb["t0"]))
            reg = str(ov.get("region") or "")
            key_reg = reg.split("|")[-1] if reg else ""
            # a *map name* is compared by the place it names; a counter's `sub`
            # (`620 km / BELGIUM`) is a unit label, not a second name, so a
            # country label may stand beside it
            if not key_reg and ov.get("kind") in ("label", "capital"):
                key_reg = labels_v2.resolve(txt) or ""
            # normalize the place key the same way as the word key: the atlas
            # string and the alias table can differ in Unicode composition
            items.append([round(a, 3), round(z, 3), bi, b, tb, ov, _norm(txt),
                          _norm(key_reg.split("|")[-1]) if key_reg else ""])
    items.sort(key=lambda r: (r[0], 0 if not r[5].get("auto") else 1))
    keep = []
    for r in items:
        a, z, bi, b, tb, ov, key, key_reg = r
        clash = None
        for k in keep:
            if k[5].get("_culled"):
                continue
            same_word = k[6] == key
            same_place = bool(key_reg and k[7] == key_reg
                              and (ov.get("auto") or k[5].get("auto")))
            if not (same_word or same_place):
                continue
            # the windows are compared with the fade included: a name is still
            # on the frame 0.18 s after its end, and the gate samples frames
            if min(z + FADE_E, k[1] + FADE_E) - max(a - FADE_E, k[0] - FADE_E) > 0.02:
                clash = k
                break
        if clash is None:
            # a name that comes back after a breath in the same beat is the same
            # name still up: merge instead of a flicker
            for k in keep:
                if k[5].get("_culled") or k[6] != key or k[2] != bi:
                    continue
                if 0.0 <= a - k[1] <= MERGE_GAP:
                    k[5]["b"] = round(max(k[1], z) - k[4]["t0"], 3)
                    k[1] = max(k[1], z)
                    ov["_culled"] = True
                    log.append({"rule": "label:dedupe:merge", "beat": b.get("id"),
                                "text": key, "into": k[5].get("text")})
                    clash = k
                    break
            if clash is not None:
                continue
            keep.append(r)
            continue
        if not ov.get("auto") and clash[5].get("auto"):
            # the authored copy wins: the auto one before it is what gives way
            old_b = clash[5].get("b")
            new_z = max(clash[0], a - 0.12)
            if new_z - clash[0] >= FADE_MIN:
                clash[5]["b"] = round(new_z - clash[4]["t0"], 3)
                clash[1] = new_z
                log.append({"rule": "label:dedupe:trim", "beat": clash[3].get("id"),
                            "text": key, "b_from": old_b, "b_to": clash[5]["b"]})
            else:
                # no room to keep the auto copy short: it goes, and the authored
                # name takes its place in the running set
                clash[5]["_culled"] = True
                log.append({"rule": "label:dedupe:drop", "beat": clash[3].get("id"),
                            "text": clash[6], "why": "the authored name says the same"})
            keep.append(r)
            continue
        new_a = min(z, clash[1] + 0.12)
        if z - new_a >= FADE_MIN:
            old_a = ov.get("a")
            ov["a"] = round(new_a - tb["t0"], 3)
            log.append({"rule": "label:dedupe:delay", "beat": b.get("id"), "text": key,
                        "a_from": old_a, "a_to": ov["a"]})
            keep.append(r)
            continue
        new_z = min(z, clash[0] - 0.12)
        if new_z - a >= FADE_MIN:
            ov["b"] = round(new_z - tb["t0"], 3)
            log.append({"rule": "label:dedupe:trim", "beat": b.get("id"), "text": key,
                        "b_to": ov["b"]})
            keep.append(r)
            continue
        ov["_culled"] = True
        log.append({"rule": "label:dedupe:drop", "beat": b.get("id"), "text": key})


MERGE_GAP = 1.20         # s: a name that returns inside this is the same name
# Shortest span a de-duplicated name may keep: TEXT_DWELL wants 1.30 s of visible
# time and the fade-out is another 0.18, so a trimmed copy shorter than this is
# a name the viewer cannot read (greenland `Greenland` read 1.133 s).
FADE_MIN = 1.48
FADE_E = 0.20            # a name is still visible this long past its window


def _boxes_overlap(ov_a, ov_b, t):
    """Do two overlays' boxes share more than 12 % of the smaller one at t?"""
    try:
        import comp
        import gv2
        story = _BOX_CTX.get("story")
        tl = _BOX_CTX.get("tl")
        cam = _BOX_CTX.get("cam")
        if not story or not cam:
            return True
        comp.ensure_plan(story, tl, cam)
        c = cam.at(t)
        items = comp.collect(story, tl, c, t)
        comp.layout(items, c, t)
        boxes = {}
        for it in items:
            if it["ov"] is ov_a or it["ov"] is ov_b:
                boxes[id(it["ov"])] = it.get("box")
        ba, bb = boxes.get(id(ov_a)), boxes.get(id(ov_b))
        if not ba or not bb or ba[2] <= ba[0] or bb[2] <= bb[0]:
            return True
        ix = max(0.0, min(ba[2], bb[2]) - max(ba[0], bb[0]))
        iy = max(0.0, min(ba[3], bb[3]) - max(ba[1], bb[1]))
        small = min((ba[2] - ba[0]) * (ba[3] - ba[1]), (bb[2] - bb[0]) * (bb[3] - bb[1]))
        return (ix * iy) > 0.12 * max(1.0, small)
    except Exception:                                             # noqa: BLE001
        return True


_BOX_CTX = {}


def pass_tag_cleanup(story, tl, log):
    """A context tag is dropped when a real country label says the same word.

    `stage:country_label` is seated on its own country and `pass_label_visible`
    guarantees it is drawn, so a tag that repeats it is a second name on the
    frame (chile printed `Chile` twice at 10.4 s). Tags only; an authored label
    is never touched, and a tag whose word has no country label stays.
    """
    names = set()
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("auto") == "stage:country_label" and ov.get("text"):
                names.add(str(ov["text"]).strip())
    if not names:
        return
    import comp
    import gv2
    cam = None
    try:
        cam = gv2.build_camera(story, tl)
    except Exception:                                             # noqa: BLE001
        cam = None
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("auto") not in ("stage:no_empty:tag", "event:tag"):
                continue
            if str(ov.get("text") or "").strip() not in names:
                continue
            if cam is None:
                continue
            # only when the country label is really on the frame for that moment
            t0 = tb["t0"] + float(ov.get("a") or 0)
            t1 = tb["t0"] + float(ov.get("b") or 2)
            shown = False
            for tt in (t0 + 0.2, 0.5 * (t0 + t1), t1 - 0.2):
                try:
                    c = cam.at(tt)
                    items = comp.collect(story, tl, c, tt)
                    comp.layout(items, c, tt)
                except Exception:                                 # noqa: BLE001
                    continue
                for it in items:
                    if it["ov"].get("auto") == "stage:country_label" and \
                            str(it["ov"].get("text") or "").strip() == str(ov.get("text")).strip():
                        bb = it.get("box")
                        if bb and bb[2] > bb[0] and bb[2] > 8 and bb[0] < 1080 - 8:
                            shown = True
                if shown:
                    break
            if shown:
                ov["_culled"] = True
                log.append({"rule": "tag:drop", "beat": b.get("id"), "text": ov.get("text")})
            try:
                comp._PLAN_FOR = None
            except Exception:                                     # noqa: BLE001
                pass


# ----------------------------------------------------------------- passes
def pass_cover(story, tl, log):
    import comp
    voc = vocab(story)
    for c in comp.caption_cues(tl):
        t0, t1 = c["t0"], c["t1"]
        if t1 - t0 < 0.2:
            continue
        wins = windows(story, tl)
        cov = coverage(story, tl, t0, t1, wins)
        if cov >= COVER_MIN:
            continue
        clause = tl["beats"][c["beat"]]["clauses"]
        say = " ".join(cl.get("say", "") for cl in clause
                       if min(cl["t1"], t1) - max(cl["t0"], t0) > 0.15) or c["cap"]
        text = c["cap"] + " " + say
        # 1. the first device of this cue's own beat that only starts after the
        #    cue does: pull it in to the cue (line-work and map devices first)
        bi = c["beat"]
        tb = tl["beats"][bi]
        late = [w for w in wins if w["beat"] == bi and w["a"] > t0 + 0.05
                and w["a"] < tb["t1"] + 0.3]
        late.sort(key=lambda w: (w["kind"] in ("label", "capital", "number", "chip",
                                               "wordmark"), w["a"]))
        if late:
            w = late[0]
            obj = w["obj"]
            old = obj.get("a", 0)
            obj["a"] = round(max(t0 - tb["t0"] - 0.08, -0.4), 3)
            log.append({"rule": "cover:pull", "cue": c["cap"], "kind": w["kind"],
                        "a_from": old, "a_to": obj["a"]})
            if coverage(story, tl, t0, t1) >= COVER_MIN:
                continue
        # 2. the cue names a line: the episode's nearest route, shown for the cue
        if names_line(text):
            src = _nearest_route(story, tl, t0)
            if src is not None:
                ov = copy.deepcopy(src)
                ov.update(a=round(t0 - tb["t0"] - 0.08, 3), b=round(t1 - tb["t0"] + 0.30, 3),
                          reveal=min(0.5, float(src.get("reveal", 0.5)) or 0.5),
                          auto="cover:route")
                story["beats"][bi].setdefault("overlays", []).append(ov)
                log.append({"rule": "cover:route", "cue": c["cap"]})
                if coverage(story, tl, t0, t1) >= COVER_MIN:
                    continue
        # 3. the cue names a region; 4. else the episode's own subject
        regs = named_regions(text, voc)[:2]
        why = "named in the caption" if regs else "episode subject carried under the line"
        if not regs:
            p = _primary_subject(story)
            regs = [p] if p else []
        for r in regs:
            _add_fill(story, tl, r, t0 - 0.12, t1 + 0.25, why, "cover:fill")
            log.append({"rule": "cover:fill", "cue": c["cap"], "region": r})


def pass_figure_agree(story, tl, log):
    """One reading per screen: a counted plate never argues with a measure.

    Chile 7.0 s read `3,881 km` in the counted plate while the measure's own
    label read `4,270 km` and the caption said four thousand two hundred seventy
    — one line, two numbers, on one frame. The measure's reading is the geometry
    of the shot and cannot move, so the count is what gives way: a number that
    restates a measure's figure while that measure is on screen is set instead of
    counted (the climb to a figure the frame already states is the only thing it
    adds). Numbers that are *not* restated by a measure keep their count.
    """
    import comp
    meas = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for i, ov in enumerate(b.get("overlays") or []):
            if ov.get("kind") != "measure" or ov.get("_culled"):
                continue
            a, z = comp._frames_of(ov, tb)
            meas.append((a + 0.17, z if z is not None else a + 8.0,
                         comp.measure_reading(ov)[1], f"{b['id']}#{i:02d}"))
    if not meas:
        meas = []          # no measure this episode: the plate rule still applies
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("kind") not in ("number", "chip", "display") or not ov.get("count"):
                continue
            # a plate that prints the same length in two units (`5,614 km` over
            # `3,488 mi`) cannot animate one of them: while it counts, the two
            # lines claim two lengths (dingo 10.6 s: `1993 km` over `3,488 mi`)
            ms = comp.KM_RE.search(str(ov.get("sub") or ""))
            mm = comp.KM_RE.search(str(ov.get("text") or ""))
            if ms and mm:
                sv = float(ms.group(1).replace(",", ""))
                if ms.group(2).lower().startswith("mi"):
                    sv *= comp.KM_PER_MI
                mv = float(mm.group(1).replace(",", ""))
                if mm.group(2).lower().startswith("mi"):
                    mv *= comp.KM_PER_MI
                if abs(sv - mv) <= max(1.0, 0.01 * mv):
                    ov.pop("count", None)
                    ov["dur"] = 0.0
                    ov["_figure_fixed"] = True
                    log.append({"rule": "figure:freeze", "beat": b.get("id"),
                                "text": ov.get("text"), "sub": ov.get("sub"),
                                "why": "the plate prints one figure in two units"})
                    continue
            m = comp.KM_RE.search(str(ov.get("text") or ""))
            if not m:
                continue
            v = float(m.group(1).replace(",", ""))
            if m.group(2).lower().startswith("mi"):
                v *= comp.KM_PER_MI
            a, z = comp._frames_of(ov, tb)
            z = z if z is not None else a + 8.0
            for ma, mz, mv, lab in meas:
                if mz < a - 1e-6 or ma > z + 1e-6:
                    continue
                if abs(v - mv) <= max(1.0, 0.01 * mv):
                    ov.pop("count", None)
                    # dur 0 so comp.count_text reads the authored text from the
                    # first frame (it appends the unit again otherwise)
                    ov["dur"] = 0.0
                    ov["_figure_fixed"] = True
                    log.append({"rule": "figure:freeze", "beat": b.get("id"),
                                "text": ov.get("text"), "measure": lab,
                                "why": "the count restates the measure's own reading"})
                    break
    # two different lengths are never on screen at the same time. A plate that
    # restates the same figure may hand over (that is a continuation); a plate
    # with a *different* number is a second claim about the same thing, so the
    # earlier one ends when the later one starts, and is opened early enough to
    # keep its own MIN_DWELL (dingo 10.5-12.0 s: `2,927 km` and `5,614 km` were
    # both up, 1.4 s of two lengths for one fence).
    plates = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("kind") not in ("number", "chip", "display") or ov.get("_culled"):
                continue
            m = comp.KM_RE.search(str(ov.get("text") or ""))
            if not m:
                continue
            v = float(m.group(1).replace(",", ""))
            if m.group(2).lower().startswith("mi"):
                v *= comp.KM_PER_MI
            a, z = comp._frames_of(ov, tb)
            plates.append([a, z if z is not None else a + 8.0, v, ov, tb, b])
    plates.sort(key=lambda r: r[0])
    for i in range(len(plates)):
        for j in range(i + 1, len(plates)):
            a1, z1, v1, ov1, tb1, b1 = plates[i]
            a2, z2, v2, ov2, tb2, b2 = plates[j]
            if a2 > z1 + 1e-6:
                continue
            if abs(v1 - v2) <= max(1.0, 0.01 * max(v1, v2)):
                continue          # the same reading hands over: one length, two plates
            old = ov1.get("b")
            need = float(comp.MIN_DWELL.get(ov1["kind"], 1.3)) + comp.FADE_OUT
            b_new = a2 - 0.06
            b_rel = b_new - float(tb1["t0"])
            a_rel = min(float(ov1.get("a") or 0.0), b_rel - need)
            ov1["a"] = round(max(-0.35, a_rel), 3)
            ov1["b"] = round(max(b_rel, ov1["a"] + need - 0.02), 3)
            plates[i][0] = float(tb1["t0"]) + ov1["a"]
            plates[i][1] = float(tb1["t0"]) + ov1["b"]
            log.append({"rule": "figure:apart", "beat": b1.get("id"),
                        "text": ov1.get("text"), "before": b2.get("id"),
                        "b_from": old, "b_to": ov1["b"]})


def pass_gap_carry(story, tl, log, skip_s=1.25):
    total = float(tl["total"])
    wins = windows(story, tl)
    t = skip_s
    runs, cur = [], None
    while t < total - 0.05:
        # a tint alone is an empty plate (Hormuz audit: fill-only frames 4.0,
        # 10.5, 15.5 ... 57.0 s); a breath needs a device
        bare = not any(_visible(w, t) for w in wins if w["kind"] != "fill")
        if bare and cur is None:
            cur = [t, t]
        elif bare:
            cur[1] = t
        elif cur is not None:
            runs.append(cur)
            cur = None
        t += STEP / 2
    if cur is not None:
        runs.append(cur)
    for r0, r1 in runs:
        cands = [w for w in wins if r0 - 0.6 <= w["b"] <= r0 + 0.1
                 and (w["kind"] == "fill" or w["kind"] in CARRY_KINDS)]
        end = r1 + 0.2
        # the camera is usually already on the next subject in the breath, so a
        # carried device of the old beat is off screen (Hormuz 47.9-48.8 s: a
        # plate with only a tint). The next beat's first map name / line is
        # pulled in to the gap instead when it is that close.
        try:
            import gv2
            cam_g = gv2.build_camera(story, tl).at(0.5 * (r0 + r1))
        except Exception:                                         # noqa: BLE001
            cam_g = None

        def on_screen(w):
            o = w["obj"]
            if cam_g is None:
                return True
            pts = o.get("pts") or o.get("path") or ([o["geo"]] if o.get("geo") else None)
            if not pts and o.get("along"):
                pts = next((ov.get("pts") for b_ in story["beats"] for ov in b_.get("overlays") or []
                            if ov.get("id") == o["along"] and ov.get("pts")), None)
                if pts:
                    f0, f1 = o.get("span") or (0.0, 1.0)
                    n_ = len(pts)
                    pts = pts[int(f0 * (n_ - 1)):int(f1 * (n_ - 1)) + 1] or pts
            if not pts:
                # a region name is seated for its whole window's framing, which
                # the breath does not share (Hormuz 47.5 s: `Yemen` at y = -95)
                return o.get("kind") not in ("label",)
            return any(-40 <= x <= 1120 and -40 <= y <= 1960
                       for x, y in (cam_g(float(p[0]), float(p[1])) for p in pts))
        nxt = [w for w in wins if r0 - 0.05 <= w["a"] <= r1 + 0.8 and w["kind"] in (
            "label", "capital", "route", "pipeline", "pulse", "prop") and w["obj"].get("a") is not None
            and on_screen(w)]
        cands = [w for w in cands if w["kind"] == "fill" or on_screen(w)] or cands
        if nxt and r1 - r0 >= 0.3:
            w = min(nxt, key=lambda w: (w["kind"] not in ("route", "pipeline"),
                                        w["kind"] not in ("label", "capital"), w["a"]))
            tb = tl["beats"][w["beat"]]
            old = w["obj"].get("a")
            w["obj"]["a"] = round(max(r0 - 0.30 - tb["t0"], -1.5), 3)   # in, not still popping
            log.append({"rule": "gap:pull_next", "at": [round(r0, 2), round(r1, 2)],
                        "kind": w["kind"], "a_from": old, "a_to": w["obj"]["a"]})
            continue
        if cands:
            # a device bridges the breath, not a bare tint: the gap after a jump
            # cut read as an empty plate (Hormuz 0:04, 0:10, 0:15 ...)
            w = max(cands, key=lambda w: (w["kind"] != "fill", w["kind"] in ("route", "pipeline"),
                                          w["b"]))
            tb = tl["beats"][w["beat"]]
            old = w["obj"].get("b")
            w["obj"]["b"] = round(end - tb["t0"], 3)
            log.append({"rule": "gap:carry", "at": [round(r0, 2), round(r1, 2)],
                        "kind": w["kind"], "b_from": old, "b_to": w["obj"]["b"]})
        else:
            p = _primary_subject(story)
            if p:
                _add_fill(story, tl, p, r0 - 0.1, end, "carried through the breath", "gap:fill")
                log.append({"rule": "gap:fill", "at": [round(r0, 2), round(r1, 2)], "region": p})
        wins = windows(story, tl)


STOP = {"the", "a", "an", "in", "on", "of", "and", "but", "so", "then", "its", "their"}


def _subject_phrase(sentence, num_word):
    s = sentence.strip()
    i = _norm(s).find(_norm(num_word).strip())
    head = s[:i] if i > 0 else s
    for m in SUBJECT_VERB.finditer(head):
        np_ = head[:m.start()].strip(" ,.;:")
        np_ = re.sub(r"^(and|but|so|then)\s+", "", np_, flags=re.I)
        content = [w for w in np_.split() if _norm(w) not in STOP]
        if content and len(np_.split()) <= 4:
            return np_
    return None


def pass_number_context(story, tl, log):
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if number_ok(ov):
                continue
            text = str(ov.get("text") or "")
            a = tb["t0"] + float(ov.get("a", 0))
            clauses = sorted(tb["clauses"], key=lambda cl: abs(cl["t0"] - a))
            cl = clauses[0] if clauses else {"say": b.get("say", ""), "cap": ""}
            say, cap = cl.get("say", ""), cl.get("cap", "")
            words = [w.strip(",.") for w in _words(say + " " + cap)]
            sym = next((CURRENCY[w] for w in words if w in CURRENCY), None)
            unit = None
            if not sym:
                unit = next((w for w in words if w in UNIT_WORDS), None)
            key = next((w for w in _words(text) if w.strip(",.") in MAGNITUDE
                        or re.fullmatch(r"\d[\d,.]*", w.strip(",."))), text)
            subj = _subject_phrase(say, key) or _subject_phrase(b.get("say", ""), key)
            if not subj:
                tw = {_norm(x).strip(",.:;") for x in text.split()}
                rest = " ".join(w for w in cap.split() if _norm(w).strip(",.:;") not in tw)
                rest = rest.strip(" ,.:;")
                subj = rest or None
            if sym and not any(c in text for c in "$€£¥"):
                ov["text"] = f"{sym}{text}" if re.match(r"\d", text) else f"{sym} {text}"
            elif unit and not has_unit(text):
                ov["text"] = f"{text} {unit}"
            if subj and not ov.get("sub"):
                ov["sub"] = subj.upper() if ov.get("kind") in ("display", "wordmark") else subj
            if not number_ok(ov):
                # A whole caption under a digit becomes a second caption and
                # a box big enough to cover the region. Three words is a label.
                ov["sub"] = " ".join((cap or say).split()[:3])
            ov["auto"] = "number_context"
            log.append({"rule": "number_context", "text_from": text, "text_to": ov["text"],
                        "sub": ov.get("sub")})


def pass_label_dup(story, tl, log):
    """A label that repeats the caption under it says the same thing twice.

    The greenland opener did exactly that at 5.0 s: the caption read "a small
    patch" while a decorative label at pos [0.78, 0.58] printed the same words
    over the Baltic — the caption is already on screen, and a label with only a
    `pos` has no region to sit on. A label the author wants to keep can say
    `keep: true`.
    """
    for b, tb in zip(story["beats"], tl["beats"]):
        caps = set()
        for cl in tb.get("clauses") or []:
            for key in ("cap", "say"):
                t = _norm(str(cl.get(key) or ""))
                if t:
                    caps.add(t)
        ovs = b.get("overlays") or []
        keep = []
        for ov in ovs:
            if ov.get("kind") not in ("label", "chip", "pathtext") or ov.get("keep"):
                keep.append(ov)
                continue
            text = _norm(str(ov.get("text") or ""))
            anchored = bool(ov.get("geo") or ov.get("region") or ov.get("leader") or ov.get("track"))
            if text and (text in caps or (not anchored and len(text.split()) > 1
                                          and any(text in c for c in caps))):
                log.append({"rule": "label:dup-caption", "beat": b.get("id"),
                            "text": ov.get("text"), "anchored": anchored})
                continue
            keep.append(ov)
        if len(keep) != len(ovs):
            b["overlays"] = keep


def pass_crowd_handoff(story, tl, log):
    """Two crowds on one region never share the screen: the earlier one hands
    over when the next one enters (b10/b11 drew 22 + 26 figures on one spot)."""
    import comp
    crowds = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("kind") == "crowd":
                a, z = comp._frames_of(ov, tb)
                crowds.append((a, z if z is not None else a + 8.0, ov, tb))
    crowds.sort(key=lambda c: c[0])
    for (a0, z0, o0, tb0), (a1, z1, o1, tb1) in zip(crowds, crowds[1:]):
        same = (o0.get("region") or o0.get("geo")) == (o1.get("region") or o1.get("geo"))
        if same and z0 > a1:
            old = o0.get("b")
            o0["b"] = round(max(a1, a0 + 0.5) - tb0["t0"], 3)
            log.append({"rule": "crowd:handoff", "b_from": old, "b_to": o0["b"]})


def pass_stage(story, tl, log):
    """Generic staging the author does not have to repeat on every beat.

    * a fill with no `wipe` eases in over 0.55 s (set `wipe: 0` to pop)
    * a bare magnitude number counts up (`count`); a 4-digit year does not
    * a route that is a front, a flow or a station list draws on (`reveal`)
    * the second copy of a prop `pid` holds instead of popping again
    """
    import staging
    for b, tb in zip(story["beats"], tl["beats"]):
        for f in (b.get("plate") or {}).get("fills") or []:
            # an authored envelope (stagecraft `ease` / `transfer` / `from`)
            # keeps its own reveal
            if "wipe" not in f and not (f.get("ease") or f.get("transfer") or f.get("from")):
                f["wipe"] = 0.55
                log.append({"rule": "stage:wipe", "beat": b.get("id"),
                            "region": f.get("region") if isinstance(f.get("region"), str)
                            else f.get("name")})
            elif "wipe" not in f and f.get("ease") and not (f.get("transfer") or f.get("from")) \
                    and float(f["ease"]) < 0.35:
                # an authored ramp shorter than 0.35 s reads as a pop at 30 fps
                # (the dingo state fills arrived over 0.12 s). Hold the ease but
                # give it the floor the eye needs.
                log.append({"rule": "stage:ease-min", "beat": b.get("id"),
                            "from": float(f["ease"]), "to": 0.35})
                f["ease"] = 0.35
        for ov in b.get("overlays") or []:
            if ov.get("kind") == "number" and "count" not in ov:
                n = staging.parse_count(ov.get("text"))
                if n is not None:
                    ov["count"] = [0, n]
                    ov.setdefault("dur", 0.75)
                    log.append({"rule": "stage:count", "beat": b.get("id"), "text": ov.get("text")})
            if ov.get("kind") == "route" and (
                    ov.get("flow") or ov.get("front") or ov.get("stations")
                    or ov.get("style") in ("front", "flow")) and not ov.get("reveal"):
                ov["reveal"] = 1.15
                log.append({"rule": "stage:reveal", "beat": b.get("id")})
            if ov.get("kind") == "route" and ov.get("stations") and not ov.get("station_labels"):
                # Station names are real labels, so the text planner keeps them
                # off the stroke, the caption and each other. The disc stays
                # on the route; the word is planned with everything else.
                reveal = float(ov.get("reveal") or 1.15)
                a0 = float(ov.get("a", 0))
                for s in ov["stations"]:
                    # border/stagecraft stations ([lon, lat] or {geo, label})
                    # carry no `name` and draw their own discs
                    if not isinstance(s, dict) or not s.get("name") or not s.get("geo"):
                        continue
                    frac = staging.project_frac(ov.get("pts") or [s["geo"]], s["geo"])
                    b.setdefault("overlays", []).append({
                        "kind": "label", "text": str(s["name"]), "geo": list(s["geo"]),
                        "a": round(a0 + reveal * frac * 0.85, 3),
                        "b": ov.get("b"), "fs": 0.85, "auto": "stage:station",
                    })
                ov["station_labels"] = True
                log.append({"rule": "stage:station", "beat": b.get("id"),
                            "n": len(ov["stations"])})
    seen = {}
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "prop" or not ov.get("pid"):
                continue
            a, z = __import__("comp")._frames_of(ov, tb)
            z = z if z is not None else a + 8.0
            prev = seen.get(ov["pid"])
            if prev is not None and a <= prev + 0.5 and ov.get("enter") != "pop":
                ov["enter"] = "hold"
                ov["fade_in"] = 0
                log.append({"rule": "stage:persist", "pid": ov["pid"], "beat": b.get("id")})
            seen[ov["pid"]] = z


def pass_linework(story, tl, log):
    """Defaults for a route that already opted into draw-on.

    A rider, a station list or flow with no ``reveal`` would sit on a finished
    stroke, which is the mesh the stories were trying to leave. ``ends: true``
    becomes a cap on the first and last vertex. Routes that use none of these
    fields are left alone.
    """
    for b in story["beats"]:
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "route":
                continue
            # an authored `reveal: 0` (instant line, e.g. the flight arc) stays
            if (isinstance(ov.get("rider"), dict) or ov.get("stations") or ov.get("flow")) \
                    and ov.get("reveal") is None:
                ov["reveal"] = 2.6
                ov["auto"] = "linework"
                log.append({"rule": "linework", "beat": b["id"], "reveal": 2.6})
            if ov.get("ends") is True and isinstance(ov.get("pts"), list) and len(ov["pts"]) >= 2:
                ov["ends"] = [{"geo": list(ov["pts"][0]), "label": "START"},
                              {"geo": list(ov["pts"][-1]), "label": "END"}]
                ov["auto"] = "linework"
                log.append({"rule": "linework", "beat": b["id"], "ends": True})


def pass_ease(story, tl, log):
    """Fills that the story asked to ease (``autodirect.ease``) ramp instead of popping.

    Off unless the story sets ``"autodirect": {"ease": true}``, so episodes that
    were timed against the 0.18 s fade stay on it.
    """
    for b in story["beats"]:
        for f in (b.get("plate") or {}).get("fills") or []:
            if f.get("ease") is None:
                f["ease"] = 0.62
                log.append({"rule": "fill_ease", "beat": b["id"],
                            "region": f.get("region") if isinstance(f.get("region"), str) else "inline"})
        for ov in b.get("overlays") or []:
            if ov.get("kind") == "number" and ov.get("count") and not ov.get("dur"):
                ov["dur"] = 1.4
                ov["auto"] = "number_ease"
                log.append({"rule": "number_ease", "beat": b["id"], "text": ov.get("text")})


# --------------------------------------------------------------- camera arrival
ARRIVE_FRAC = 0.85       # of the move to a beat's key: the camera has arrived
MID_BAND = (0.18, 0.82, 0.10, 0.70)   # x0, x1, y0, y1 of "subject sits mid-frame"


def _cam_key(c):
    import math
    return (float(c.lon), math.log(max(0.02, float(c.hd))), float(c.lat))


def _dist3(a, b):
    import math
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def cam_arrive_t(cam, t0, t1, frac=ARRIVE_FRAC):
    """When the camera has covered `frac` of its move between t0 and t1.

    A move's key time is its *arrival* (camera_burst.comps_from_story), and the
    engine eases into it, so 85 % of the displacement is reached well before the
    key. A device about the destination may not be on screen before that.
    """
    if t1 - t0 < 0.05:
        return t0
    k0, k1 = _cam_key(cam.at(t0)), _cam_key(cam.at(t1))
    total = _dist3(k0, k1)
    if total < 1e-6:
        return t0
    n = max(2, int((t1 - t0) / 0.05))
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        if 1.0 - _dist3(_cam_key(cam.at(t)), k1) / total >= frac:
            return t
    return t1


def region_on_frame(cam, region, band=None):
    """Is the region's main landmass inside the frame (or the middle band)?"""
    return visible_region(cam, region, band) is not None


# A country whose polygon the atlas splits across the world: `France` in
# Natural Earth is metropolitan France *and* Guyane, and a name written while the
# camera is on Guyane has to be held inside Guyane (the france_brazil 58 s and
# 62 s `France` labels sat over Suriname).
OVERSEAS = {"France": ["France|Guyane française"], "Brazil": ["Brazil|Amapá"]}


def _bbox_on_frame(cam, g, band=None):
    minx, miny, maxx, maxy = g.bounds
    xs, ys = [], []
    for lon, lat in ((minx, miny), (maxx, miny), (minx, maxy), (maxx, maxy)):
        x, y = cam(lon, lat)
        xs.append(x)
        ys.append(y)
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    if band is None:
        return not (x1 < 20 or x0 > 1060 or y1 < 20 or y0 > 1900)
    bx0, bx1, by0, by1 = band
    return not (x1 < bx0 * 1080 or x0 > bx1 * 1080 or y1 < by0 * 1920 or y0 > by1 * 1920)


def visible_region(cam, region, band=None):
    """The atlas region to hold a name to, as the camera sees it.

    `region` is returned when its main landmass is on the frame; a country split
    across the world (France / Guyane) falls back to whichever of its overseas
    parts is the one on screen; None when none of them is on screen at all.
    """
    import labels_v2
    key = region.split("|")[0] if "|" in region else region
    g = labels_v2.main_mass(region)
    if g is not None and _bbox_on_frame(cam, g, band):
        return region
    for alt in OVERSEAS.get(key, []):
        gm = labels_v2.main_mass(alt)
        if gm is not None and _bbox_on_frame(cam, gm, band):
            return alt
    # the main mass is off frame but another part of the same country is on it
    gp = labels_v2.polygon(region)
    if gp is not None:
        for part in getattr(gp, "geoms", []):
            if _bbox_on_frame(cam, part, band):
                return region
    return None


def seat_fits(cam, region, text, fs=None):
    """Can a region name of this length sit on its seat without being dragged?

    The layout clamps a label that runs past the frame edge or into the caption
    band, and a clamp *moves the word off its country* — which is how
    `Switzerland` came up at 13.0 s, 200 px above its own seat. The sprite size
    is estimated from the label size (the planner re-fits it later, but an
    estimate is enough to know whether the box fits at all).
    """
    import labels_v2
    try:
        sites = labels_v2.sites(region)
    except Exception:                                             # noqa: BLE001
        sites = []
    if not sites:
        return False
    size = float(fs or 66.0)
    w = size * 0.56 * max(3, len(str(text)))
    h = size * 1.20
    lon, lat = sites[0]
    x, y = cam(lon, lat)
    bot = float(getattr(__import__("gv2"), "CAPTION_Y", 0.72 * 1920)) - 0.055 * 1920
    return (26 <= x - w / 2 and x + w / 2 <= 1080 - 26
            and 26 <= y - h / 2 and y + h / 2 <= bot)


def seat_on_frame(cam, region, margin=0.10):
    """Is the seat a region label will be given (its own polylabel) on screen?

    A region's bounding box can touch the middle of the frame while its label
    seat is still off it — france_brazil's `Switzerland` came up at 13.17 s with
    the country in shot and the seat 1 s away, and the name hung at the margin.
    """
    import labels_v2
    try:
        sites = labels_v2.sites(region)
    except Exception:                                             # noqa: BLE001
        sites = []
    if not sites:
        return False
    lon, lat = sites[0]
    x, y = cam(lon, lat)
    mx, my = margin * 1080, margin * 1920
    return -mx <= x <= 1080 + mx and -my <= y <= 1920 + my


def _subject_region(ov):
    """The atlas region a device is about (full key: `France|Guyane française`).

    The part after `|` is an ADM-1 ring *of another country* — stripping it left
    `Guyane française`, which the atlas has no admin-0 feature for, so every
    label in Guyane read as "subject off frame".
    """
    import labels_v2
    reg = str(ov.get("region") or "")
    if reg:
        return reg
    for key in ("text", "sub"):
        r = labels_v2.resolve(str(ov.get(key) or ""))
        if r:
            return r
    return None


def pass_arrive(story, tl, log):
    """A chip about a place waits for the camera to get there.

    2026-11-19 (france_brazil strip): `620 km BELGIUM` was on screen from 10.5 s
    while the camera was still over the Pyrenees, and `623 km SPAIN` floated over
    open water for the first second of its span. The share of a cue window that
    shows a subject was already measured (SUBJECT_COVER); what was missing is the
    simple fact that a name about the destination cannot lead the arrival.
    """
    import comp
    import gv2
    try:
        cam = gv2.build_camera(story, tl)
    except Exception:                                             # noqa: BLE001
        return
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        moves = ((b.get("cam") or {}).get("moves") or [])
        if not moves:
            continue
        t_key = tb["t0"] + float(moves[0][0])
        if t_key <= tb["t0"] + 0.1 or t_key > tb["t1"] + 0.03:
            continue
        t_arr = cam_arrive_t(cam, tb["t0"], min(t_key, tb["t1"]))
        for ov in b.get("overlays") or []:
            if ov.get("_culled") or ov.get("keep"):
                continue
            if ov.get("kind") not in ("number", "chip", "label"):
                continue
            reg = _subject_region(ov)
            if not reg:
                continue
            a = float(ov.get("a") or 0)
            la = tb["t0"] + a
            # the destination has to be on the frame, in the middle of it
            t_sub = None
            # the subject may be a later key of the same beat (b03 moves
            # Belgium -> Switzerland), so the whole beat is searched
            n = max(2, int((tb["t1"] - tb["t0"]) / 0.1))
            for i in range(n + 1):
                t = tb["t0"] + i * 0.1
                in_frame = (seat_fits(cam.at(t), reg, ov.get("text"),
                                      comp.LABEL_FS * float(ov.get("fs") or 1.0))
                            if ov.get("kind") in ("label", "capital")
                            else region_on_frame(cam.at(t), reg, MID_BAND))
                if in_frame and t >= t_arr - 0.05:
                    t_sub = t
                    break
            if t_sub is None:
                t_sub = max(t_arr, la)
            if t_sub <= la + 0.10:
                continue
            need = float(comp.MIN_DWELL.get(ov["kind"], 1.30)) + comp.FADE_OUT
            old_a, old_b = ov.get("a"), ov.get("b")
            ov["a"] = round(t_sub - tb["t0"] + 0.02, 3)
            z = float(ov["b"]) if ov.get("b") is not None else (tb["t1"] - tb["t0"])
            if (z - ov["a"]) < need:
                ov["b"] = round(ov["a"] + need + 0.10, 3)
            log.append({"rule": "arrive:delay", "beat": b.get("id"),
                        "text": str(ov.get("text") or "")[:24], "region": reg,
                        "a_from": old_a, "a_to": ov["a"], "b_from": old_b, "b_to": ov.get("b")})


def pass_land_lock(story, tl, log):
    """A country's name sits on that country — or it is not shown at all.

    2026-11-19 (france_brazil 15-70 s strip): the compiler's own context tags are
    screen-placed, so `France` was set over the mid-Atlantic at 23 s (the country
    was not even on the frame) and over Suriname at 58 s and 62 s. A label that
    names a region is now seated on it (geo, region-aware) when the region is on
    screen, and dropped when it is not.
    """
    import comp
    import gv2
    import labels_v2
    try:
        cam = gv2.build_camera(story, tl)
    except Exception:                                             # noqa: BLE001
        return
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("_culled") or ov.get("kind") != "label":
                continue
            txt = str(ov.get("text") or "").strip()
            if not txt:
                continue
            raw = str(ov.get("region") or "")
            reg = raw or labels_v2.resolve(txt)
            if not reg:
                continue
            if "|" not in reg:
                # `Guyane française` / `Amapá` are ADM-1 rings of another country
                norm = labels_v2.resolve(reg)
                if norm:
                    reg = norm
            a, z = comp._frames_of(ov, tb)
            z = z if z is not None else a + 2.0
            seen = None
            n = 5
            hits = 0
            for i in range(n):
                t = a + (z - a) * (i + 0.5) / n
                vis = visible_region(cam.at(t), reg)
                if vis is not None:
                    hits += 1
                    seen = seen or vis
            if hits == 0:
                ov["_culled"] = True
                log.append({"rule": "label:offmap", "beat": b.get("id"), "text": txt,
                            "region": reg})
                continue
            if hits < n:
                # the place is only on screen part of the window: the name runs
                # with the place, it does not wait for a camera that left
                pass
            if not raw or (raw != seen and seen):
                # a `France` tag written while the camera is on Guyane is a name
                # about Guyane: it is held inside Guyane's ring, not metropolitan
                ov["region"] = seen or reg
                ov.pop("pos", None)
                ov["auto"] = (ov.get("auto") or "tag") + ("+land" if "+land" not in str(ov.get("auto")) else "")
                log.append({"rule": "label:seat", "beat": b.get("id"), "text": txt,
                            "region": ov["region"], "was": raw or None})


# ------------------------------------------------------------ fill continuity
FILL_GAP_MERGE = 1.25      # two windows this close are one life
FILL_GAP_BRIDGE = 4.50     # a longer breath is bridged while the region is in shot
FILL_ALPHA_MAX = 0.44      # above this the plate stops reading through the tint
FILL_FALLBACK_COL = "#9DB4C0"


FILL_ALIAS = {"guyane francaise": "France|Guyane française",
              "french guiana": "France|Guyane française",
              "amapa": "Brazil|Amapá"}


def _fill_part(cam, region, tb):
    """The part of a multi-part country the camera is actually looking at.

    Natural Earth's `France` is the metropolis *and* Guyane in one feature, so a
    fill written for `France` while the camera is on the Oyapock paints Guyane.
    Grouping by the visible part keeps one colour per area the viewer is
    looking at (Guyane blue in South America, France cream in Europe) without
    letting the colour flip inside one continuous stretch.
    """
    alias = FILL_ALIAS.get(_norm(region))
    if alias:
        return alias
    mid = cam.at(0.5 * (tb["t0"] + tb["t1"]))
    vis = visible_region(mid, region)
    return vis or region


def _region_holds(cam, region, a, b, need=0.7):
    """Is this region on screen through the whole breath a..b?"""
    if b - a < 0.05:
        return True
    n = 5
    hit = 0
    for i in range(n):
        t = a + (b - a) * (i + 0.5) / n
        if visible_region(cam.at(t), region) is not None:
            hit += 1
    return hit >= need * n


def pass_fill_continuity(story, tl, log):
    """One lit area per region: no flicker, no second tint stacking on the first.

    2026-11-19 (france_brazil strips): the compiler added a fill of its own for
    every caption cue it thought was uncovered, and the stage pass added a
    "layer under a thin frame" on top, so the same region was re-lit (and
    re-coloured) several times inside one stretch. At 49.6-52.7 s three `France`
    fills overlapped: two tints of 0.42 stack to 0.66 and the Oyapock shot went
    from jungle to a flat sand plate with a tone step where the second one
    began; Guyane read blue at 24-27 s and amber at 31-33 s for the same land.

    The rule is the one a map needs: while the region is in the camera, its
    highlight stays on (windows merge, a short breath is bridged when the land
    is still on screen), a region has exactly one colour for the whole episode,
    and no frame carries two tints of the same region.
    """
    import gv2
    try:
        cam = gv2.build_camera(story, tl)
    except Exception:                                             # noqa: BLE001
        return
    items = []
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        for f in (b.get("plate") or {}).get("fills") or []:
            reg = f.get("region")
            if not isinstance(reg, str) or not reg:
                continue
            f0, f1 = _fill_window(f, tb)
            items.append(dict(f=f, bi=bi, a=f0, b=f1, region=reg,
                              key=_fill_part(cam, reg, tb),
                              col=f.get("col"), alpha=float(f.get("alpha", 0.78)),
                              auto=f.get("auto"), why=f.get("why") or ""))
    if not items:
        return
    # one colour per area: the first authored (non-auto) fill wins, and a
    # compiler-added fill inherits it instead of inventing an amber of its own
    base = {}
    for it in sorted(items, key=lambda x: (x["a"], x["auto"] or "")):
        if it["auto"]:
            continue
        if it["key"] not in base and it["col"]:
            base[it["key"]] = (it["col"], min(FILL_ALPHA_MAX, it["alpha"]))
    groups = {}
    for it in items:
        groups.setdefault(it["key"], []).append(it)
    rebuilt = []
    for key, its in groups.items():
        its.sort(key=lambda x: x["a"])
        col, alpha = base.get(key, (FILL_FALLBACK_COL, 0.40))
        merged = []
        for it in its:
            if merged and it["a"] <= merged[-1]["b"] + FILL_GAP_MERGE:
                merged[-1]["b"] = max(merged[-1]["b"], it["b"])
                merged[-1]["src"].append(it)
            else:
                merged.append(dict(a=it["a"], b=it["b"], src=[it]))
        out = []
        for m in merged:
            if out:
                prev = out[-1]
                gap = m["a"] - prev["b"]
                if 0 < gap <= FILL_GAP_BRIDGE and _region_holds(cam, key, prev["b"], m["a"]):
                    prev["b"] = m["b"]
                    prev["src"].extend(m["src"])
                    continue
            out.append(m)
        for m in out:
            why = next((s["why"] for s in m["src"] if s["why"] and not s["auto"]),
                       next((s["why"] for s in m["src"] if s["why"]), "kept lit while the region is on screen"))
            rebuilt.append(dict(key=key, a=m["a"], b=m["b"], col=col,
                                alpha=alpha, why=why, src=m["src"]))
    # a highlight that opens the episode is on the first frame (0.00 s is a frame
    # like any other: the hook country was still unlit until 0.31 s)
    for r in rebuilt:
        if r["a"] < 1.2:
            r["a"] = 0.0
    changed = 0
    for b in story["beats"]:
        if b.get("plate") and (b["plate"].get("fills") is not None):
            b["plate"]["fills"] = []
    for r in sorted(rebuilt, key=lambda x: x["a"]):
        bi = _beat_of(tl, min(r["a"], tl["beats"][-1]["t1"] - 0.01))
        tb = tl["beats"][bi]
        if r["b"] <= r["a"] + 0.05:
            continue
        f = {"region": r["key"], "col": r["col"], "alpha": round(r["alpha"], 3),
             "a": round(r["a"] - tb["t0"], 3), "b": round(r["b"] - tb["t0"], 3),
             "ease": 0.45, "why": r["why"], "auto": "fill:continuity"}
        if r["a"] <= tb["t0"] + 1e-6:
            # the first frame is already lit: an explicit pop (FILL_EASE allows
            # wipe 0), because an ease-in from 0 would spend that frame
            f["ease"] = 0.0
            f["wipe"] = 0
        story["beats"][bi].setdefault("plate", {}).setdefault("fills", []).append(f)
        changed += 1
    log.append({"rule": "fill:continuity", "fills_in": len(items), "fills_out": changed,
                "areas": sorted(groups)})


# ------------------------------------------------------------- one top pill
TOP_BAND = 0.34          # anything whose pill sits above this shares the top


def _top_pill(ov):
    """Is this overlay drawn as a pill in the top band?"""
    k = ov.get("kind")
    pos = ov.get("pos")
    if not pos or ov.get("_culled"):
        return False
    try:
        y = float(pos[1])
    except Exception:                                             # noqa: BLE001
        return False
    if y >= TOP_BAND:
        return False
    if k == "chip":
        return True
    if k == "number" and (ov.get("sub") or ov.get("chip")):
        return True
    return False


def pass_chip_single(story, tl, log):
    """At most one pill at the top of the frame — a second one waits its turn.

    2026-11-19 (france_brazil 41-45 s / 60-62 s): `1900 THE ARBITRATION` and
    `CLAIMED BY FRANCE` were stacked, and `7,080 km TO PARIS` with `5° NORTH`,
    two dark pills eating a fifth of the frame's top. Two readings about
    different clauses now take turns inside their own windows; if neither can
    hold a readable dwell alone they are merged into one pill (main + sub).
    """
    import comp
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        pills = []
        for ov in b.get("overlays") or []:
            if not _top_pill(ov):
                continue
            a, z = comp._frames_of(ov, tb)
            z = z if z is not None else a + comp.MIN_DWELL.get(ov["kind"], 1.3)
            pills.append(dict(ov=ov, a=a, b=z))
        if len(pills) < 2:
            continue
        pills.sort(key=lambda p: p["a"])
        for i in range(len(pills) - 1):
            p, q = pills[i], pills[i + 1]
            if q["ov"].get("_culled") or p["ov"].get("_culled"):
                continue
            if q["a"] >= p["b"] - 0.05:
                continue
            need = 1.40
            lo, hi = max(p["a"], q["a"]), min(p["b"], q["b"])
            # 1. a boundary inside the overlap that leaves each pill a read
            cut = None
            for cand in (q["a"] + need, p["b"] - need):
                if lo + need - 1e-6 <= cand <= hi - need + 1e-6:
                    cut = round(cand, 3)
                    break
            if cut is not None:
                old_a, old_b = p["ov"].get("a"), p["ov"].get("b")
                p["ov"]["b"] = round(cut - tl["beats"][bi]["t0"], 3)
                q_old = q["ov"].get("a")
                q["ov"]["a"] = round(cut - tl["beats"][bi]["t0"], 3)
                log.append({"rule": "chip:turn", "beat": b.get("id"), "at": cut,
                            "a_from": old_a, "b_to": p["ov"]["b"],
                            "q_a_from": q_old, "q_a_to": q["ov"]["a"]})
                continue
            # 2. the later pill simply waits until the first one has gone
            if q["b"] - p["b"] >= need and p["b"] > q["a"]:
                q_old = q["ov"].get("a")
                q["ov"]["a"] = round(p["b"] - tl["beats"][bi]["t0"], 3)
                log.append({"rule": "chip:wait", "beat": b.get("id"),
                            "at": p["b"], "q_a_from": q_old, "q_a_to": q["ov"]["a"]})
                continue
            # 3. neither fits alone: one pill, the later reading as its sub line
            kv, dv = p["ov"], q["ov"]
            ktext = str(kv.get("text") or "")
            dtext = str(dv.get("text") or "")
            if not kv.get("sub2"):
                kv["sub2"] = dtext
                kv["b"] = max(float(kv.get("b") or 0), q["b"] - tl["beats"][bi]["t0"])
            dv["_culled"] = True
            log.append({"rule": "chip:merge", "beat": b.get("id"),
                        "kept": ktext[:20], "into_sub": dtext[:20]})


def pass_say_sync(story, tl, log, lead=0.95):
    """The camera has arrived by the time the line names the place.

    2026-11-19 (france_brazil 10.5-12 s and 16 s): `Belgium is close behind` ran
    1.7 s over the Pyrenees before the camera reached Belgium, and `The winner
    is not in Europe` was spoken while the frame was still filling with Europe
    - the zoom-out only landed as the line ended. A beat's first key is its
    arrival, so the arrival is pulled to `lead` after the beat's first cue; the
    burst then starts earlier and travels its own 0.6-0.9 s instead of waiting.

    Only when the beat changes what is on screen: the cue names a region that is
    not in shot yet, or the move widens the frame by 1.8x or more (a pull-out has
    to land on the wide frame while the line still plays). The pull never opens
    a burst gap wider than CAM_BURST allows.
    """
    import comp
    import gv2
    cues = comp.caption_cues(tl)
    keys = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for m in (b.get("cam") or {}).get("moves") or []:
            keys.append(tb["t0"] + float(m[0]))
    keys.sort()
    try:
        cam = gv2.build_camera(story, tl)
    except Exception:                                             # noqa: BLE001
        cam = None
    voc = vocab(story)
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        moves = (b.get("cam") or {}).get("moves") or []
        if not moves:
            continue
        cue = next((c for c in cues if c["beat"] == bi), None)
        if cue is None:
            continue
        t_arr = tb["t0"] + float(moves[0][0])
        # A beat may ask to be there sooner: b03's `Belgium is close behind`
        # arrives at 0.45 s so the cut does not open on 1.25 s of bare plate
        # (EMPTY_FRAME, 10.75 s).
        asked = (b.get("cam") or {}).get("arrive_lead")
        beat_lead = float(asked or lead)
        target = cue["t0"] + beat_lead
        if asked is not None:
            # an authored arrival is not a judgement call: the beat says when
            # its first composition is on. (The framing floor widens b03's shot
            # enough that `visible_region` already sees Belgium from the cut, so
            # the `new place` test below stopped pulling the move in.)
            new_t = max(tb["t0"] + 0.20, target)
            prev = max([k for k in keys if k < t_arr - 1e-6], default=None)
            if prev is not None and new_t - prev > 3.10:
                new_t = prev + 3.10
            if t_arr - new_t >= 0.20:
                new = round(new_t - tb["t0"], 3)
                shift = float(moves[0][0]) - new
                log.append({"rule": "say:camera", "beat": b.get("id"), "cue": cue["cap"][:34],
                            "arrive_from": round(t_arr, 2), "arrive_to": round(new_t, 2),
                            "move0_from": moves[0][0], "move0_to": new, "why": "authored arrive_lead"})
                moves[0] = [new] + list(moves[0][1:])
                for m in moves[1:]:
                    m[0] = round(max(0.15, float(m[0]) - shift), 3)
            continue
        if t_arr <= target + 0.15 or t_arr <= tb["t0"] + 0.2:
            continue
        new_place, wide = False, False
        if cam is not None:
            for reg in named_regions(cue["cap"], voc):
                if visible_region(cam.at(cue["t0"]), reg) is None:
                    new_place = True
            try:
                # a pull-OUT has to land on the wide frame while the line plays;
                # a dive-in reads fine arriving late (the word is about the close-up)
                wide = float(cam.at(t_arr).hd) >= 1.8 * float(cam.at(cue["t0"]).hd)
            except Exception:                                     # noqa: BLE001
                wide = False
        if not (new_place or wide):
            continue
        new_t = max(tb["t0"] + 0.20, target)
        prev = max([k for k in keys if k < t_arr - 1e-6], default=None)
        if prev is not None and new_t - prev > 3.10:
            new_t = prev + 3.10
        if t_arr - new_t < 0.20:
            continue
        new = round(new_t - tb["t0"], 3)
        shift = float(moves[0][0]) - new
        log.append({"rule": "say:camera", "beat": b.get("id"), "cue": cue["cap"][:34],
                    "arrive_from": round(t_arr, 2), "arrive_to": round(new_t, 2),
                    "move0_from": moves[0][0], "move0_to": new, "why": "pull-out" if wide else "new place"})
        moves[0] = [new] + list(moves[0][1:])
        if wide and len(moves) > 1 and shift >= 0.35:
            # a pull-out that lands earlier must not leave the shot still for
            # four seconds afterwards: the rest of the beat's move travels with
            # it (the line is playing, the camera keeps working)
            for m in moves[1:]:
                m[0] = round(max(0.15, float(m[0]) - shift), 3)


def _covers(have, reg):
    """Is `reg` already lit by a fill — exactly, or as part of another ring?

    `Brazil|Amapá` is Brazil, and a beat that already lights Amapá does not need
    a second fill for the whole country (it would repaint the same coast twice).
    """
    if reg in have:
        return True
    return any(h.split("|")[0] == reg for h in have)


def pass_named_lit(story, tl, log):
    """A country the line names and the map writes is a country that is lit.

    2026-11-19 (france_brazil 13-15 s): `Switzerland and Germany come up short`
    filled Switzerland and left Germany — named in the same breath and labelled
    on the frame — unlit. The rule then only fired for *two* names in one
    sentence with one of them already lit, which still left `Germany? Spain?`
    (1-4.5 s) and `It is with Brazil` (67-70 s) showing a bare name on bare land
    while every other border country carried a fill and an outline (user, 19:35:
    "독일도 국가명 띄워놨으면 프랑스처럼 경계면 선으로 되어있고 색상 들어가야 하는거 아니였을까?").

    Now: every region a cue names, that the map already writes a name for on
    that frame, gets the episode's own colour for that region for the length of
    the cue — the same fill + outline every other country on the plate has.
    """
    import comp
    import gv2
    voc = vocab(story)
    try:
        cam = gv2.build_camera(story, tl)
    except Exception:                                             # noqa: BLE001
        cam = None
    for c in comp.caption_cues(tl):
        regs = named_regions(c["cap"], voc)
        if not regs:
            continue
        tb = tl["beats"][c["beat"]]
        have = set()
        for b2, tb2 in zip(story["beats"], tl["beats"]):
            for f in (b2.get("plate") or {}).get("fills") or []:
                f0, f1 = _fill_window(f, tb2)
                # 60 % of the cue is enough: a fill authored to the beat's own
                # end usually stops a few tenths before the cue does
                ov = max(0.0, min(c["t1"], f1) - max(c["t0"], f0))
                if ov >= 0.6 * max(0.1, c["t1"] - c["t0"]):
                    have.add(_norm(str(f.get("region") or "")))
        for reg in regs:
            if _covers(have, _norm(reg)):
                continue
            if cam is not None and not _region_holds(cam, reg, c["t0"], c["t1"], need=0.6):
                continue
            # only a region the map is already naming: a fill without a name is
            # ground, and a cue that merely mentions a country does not tint it
            lab = None
            for b2, tb2 in zip(story["beats"], tl["beats"]):
                for ov in b2.get("overlays") or []:
                    if ov.get("kind") not in ("label", "capital") or ov.get("_culled"):
                        continue
                    if _norm(str(ov.get("region") or "")) != _norm(reg) and \
                            _norm(str(ov.get("text") or "")) != _norm(reg):
                        continue
                    a2, z2 = comp._frames_of(ov, tb2)
                    if min(c["t1"], z2) - max(c["t0"], a2) < 0.6 * max(0.1, c["t1"] - c["t0"]):
                        continue
                    lab = ov
                    break
                if lab is not None:
                    break
            if lab is None:
                # a country the episode is about, named in the cue and on the
                # frame, is lit even when its own name lost the density cap:
                # the caption asks `Spain?` and Spain has to answer
                if _norm(reg) not in {_norm(str(x)) for x in (story.get("subjects") or [])}:
                    continue
                col, al = _fill_col(story, reg)
                story["beats"][c["beat"]].setdefault("plate", {}).setdefault("fills", []).append(
                    {"region": reg, "col": col, "alpha": min(al, FILL_ALPHA_MAX),
                     "a": round(c["t0"] - tb["t0"] - 0.10, 3),
                     "b": round(c["t1"] - tb["t0"] + 0.22, 3),
                     "ease": 0.45, "why": "named in the line, on the frame",
                     "auto": "say:lit"})
                have.add(_norm(reg))
                log.append({"rule": "say:lit", "region": reg, "cue": c["cap"][:34],
                            "label": None})
                continue
            col, al = _fill_col(story, reg)
            # The fill runs with the *name* on the frame, not with the sentence
            # alone: `GERMANY` stands in the hook from 0.64 s while the cue that
            # names Germany only starts at 3.19 s, and a name on bare land for
            # two and a half seconds is the gap this pass is about.
            la, lz = comp._frames_of(lab, tb)
            a0 = min(c["t0"], la) if la else c["t0"]
            z0 = max(c["t1"], lz) if lz is not None else c["t1"]
            a0 = max(a0, tb["t0"] - 0.30)
            z0 = min(z0, tb["t1"] + 0.60)
            f = {"region": reg, "col": col, "alpha": min(al, FILL_ALPHA_MAX),
                 "a": round(a0 - tb["t0"] - 0.10, 3),
                 "b": round(z0 - tb["t0"] + 0.22, 3),
                 "ease": 0.45, "why": "named in the line under its own label",
                 "auto": "say:lit"}
            story["beats"][c["beat"]].setdefault("plate", {}).setdefault("fills", []).append(f)
            have.add(_norm(reg))
            log.append({"rule": "say:lit", "region": reg, "cue": c["cap"][:34]})


# --------------------------------------------------------------- frame fit
# 2026-11-19 (user, 19:48): "너무 줌이 되서 국가 경계선과 색상 들어가있는데 그게 짤려보이는
# 경우도 있네" — at 6-10 s (Spain), 13.5-15 s (Germany / Switzerland) and 44.6 s
# (Amapá) the beat's own country was filled and outlined, and the frame cut both
# the outline and the colour in half at the edge. A close-up of a bridge or a
# point is another thing; a beat that shows a country, a territory or a border
# has to show it whole.
#
# So a beat's camera gets a floor: `hd` is never tighter than the field that
# holds the subject polygon's bounding box inside the *available* frame — the
# top 15 % kept for the header and the bottom 22 % for the caption are not part
# of the composition. The floor is measured on the real projection, one key at a
# time, and only raises `hd` (it never zooms a beat in), and the key's centre is
# nudged only as far as the box needs to get inside.
FRAME_TOP = 0.15             # share of H the header band owns
FRAME_BOTTOM = 0.22          # share of H the caption band owns
FIT_MARGIN = 1.06            # a little air around the subject's bbox
FIT_MIN_DEG = 1.10           # a region smaller than this is a point, not a territory
FIT_MAX_HD = 40.0            # beyond this the plate is a continent, not a subject
FIT_POINT_HD = 2.2           # a beat tighter than this is a point, not a territory
FIT_MAX_SHIFT = 0.34         # a key may be re-centred by at most this share of the frame
FIT_SPAN = 0.20              # a fitted beat opens this much wider than the floor and
                             # pushes in to it: the shot keeps a move (>=0.13 H of
                             # zoom, `camera_burst.ACCEPT_M`) instead of freezing


def _region_frame_bbox(region, cam):
    """Bounding box of the piece of `region` the camera is looking at.

    A country is not always one piece on the plate: `France` is the metropolis
    *and* Guyane, so the bbox of the whole feature is 160 degrees wide and can
    never be framed. The piece with the largest share inside the frame is the
    one the beat is about.
    """
    import labels_v2
    from shapely.geometry import box as sbox
    g = labels_v2.polygon(region)
    if g is None or g.is_empty:
        return None
    lon0, lat0, lon1, lat1 = labels_v2.frame_lonlat(cam)
    rect = sbox(lon0, lat0, lon1, lat1)
    parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1e-9]
    if not parts:
        return None
    if len(parts) > 1:
        best = None
        for p in parts:
            try:
                a = p.intersection(rect).area
            except Exception:                                     # noqa: BLE001
                a = 0.0
            if best is None or a > best[0]:
                best = (a, p)
        if best is None or best[0] <= 0.0:
            return None
        g = best[1]
    b = g.bounds
    if (b[2] - b[0] < FIT_MIN_DEG * 0.2) and (b[3] - b[1] < FIT_MIN_DEG * 0.2):
        return None
    return b


def _fit_hd(bb, cam_at):
    """The `hd` at which `bb` fits the free part of the frame at this camera."""
    import gv2
    from gv2 import H, W
    c = gv2.Cam(float(cam_at.lon), float(cam_at.lat), 1.0)
    x0, y0 = c(bb[0], bb[3])
    x1, y1 = c(bb[2], bb[1])
    w, h = abs(x1 - x0), abs(y1 - y0)      # pixels at hd = 1°
    avail_w = W * 0.88
    avail_h = H * (1.0 - FRAME_TOP - FRAME_BOTTOM)
    # a box of w px at hd 1 is w/hd px at hd, so the floor is simply w/avail
    return max(w / avail_w, h / avail_h) * FIT_MARGIN


def _centre_for(bb, lon, lat, hd):
    """Shift a key just enough that `bb` lands inside the free frame.

    The projection's exact scale is not worth deriving twice (the mercator
    globals differ between the plate and the camera), so the shift is solved
    from two extra projections: how many pixels one degree of longitude and of
    latitude buys at this seat, then the offset that moves the box in. Two
    passes, because `hd` and the latitude change the scale a little.
    """
    import gv2
    from gv2 import H, W
    left, right = W * 0.06, W * 0.94
    top, bot = H * FRAME_TOP, H * (1.0 - FRAME_BOTTOM)
    lon, lat = float(lon), float(lat)
    for _ in range(2):
        c = gv2.Cam(lon, lat, float(hd))
        p0, p1 = c(bb[0], bb[3]), c(bb[2], bb[1])
        x0, y0, x1, y1 = p0[0], p0[1], p1[0], p1[1]
        dx = (left - x0) if x0 < left else ((right - x1) if x1 > right else 0.0)
        dy = (top - y0) if y0 < top else ((bot - y1) if y1 > bot else 0.0)
        if abs(dx) < 1.0 and abs(dy) < 1.0:
            break
        step = 0.5
        cx = gv2.Cam(lon + step, lat, float(hd))
        cy = gv2.Cam(lon, lat + step, float(hd))
        rx = (cx(bb[0], bb[3])[0] - x0) / step          # px per degree lon
        ry = (cy(bb[0], bb[3])[1] - y0) / step          # px per degree lat
        dlon = dx / rx if abs(rx) > 1e-6 else 0.0
        dlat = dy / ry if abs(ry) > 1e-6 else 0.0
        lim_x = FIT_MAX_SHIFT * W
        lim_y = FIT_MAX_SHIFT * H
        lon += max(-lim_x, min(lim_x, dlon))
        lat += max(-lim_y, min(lim_y, dlat))
    return lon, lat


def pass_frame_fit(story, tl, log):
    """A country the beat shows is framed whole: `hd` has a floor.

    Runs after every pass that can add a fill (`say:lit`, `cover:fill`,
    `gap:fill`) and before the passes that seat names on the result, so a label
    is planned on the camera that is actually drawn.
    """
    import comp
    import gv2
    import labels_v2
    voc = vocab(story)
    try:
        cam = gv2.build_camera(story, tl)
    except Exception:                                             # noqa: BLE001
        return
    cues = comp.caption_cues(tl)
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        moves = (b.get("cam") or {}).get("moves") or []
        if not moves:
            continue
        # a point close-up (a bridge, a launch site) is not a territory
        if any(ov.get("kind") == "pin" and not ov.get("_culled")
               for ov in b.get("overlays") or []):
            continue
        if min(float(m[3]) for m in moves) <= FIT_POINT_HD:
            continue
        fills = [str(f.get("region")) for f in (b.get("plate") or {}).get("fills") or []
                 if f.get("region")]
        pool = list(fills)
        for ov in b.get("overlays") or []:
            if ov.get("kind") in ("label", "capital") and isinstance(ov.get("region"), str):
                pool.append(str(ov["region"]))
        if not pool:
            continue
        named = set()
        for c in cues:
            if c["beat"] == bi:
                named |= {_norm(r) for r in named_regions(c["cap"], voc)}
        for ov in b.get("overlays") or []:
            if ov.get("_culled") or ov.get("kind") in ("label", "capital"):
                # a label's own text is not evidence that the beat is *about*
                # it — it is the thing being framed
                continue
            for key in ("text", "sub"):
                r = labels_v2.resolve(str(ov.get(key) or ""))
                if r:
                    named.add(_norm(r))

        # The beat is framed for the country its line *names*. A country that is
        # merely lit as ground (`France` staying cream while the Pyrenees are
        # measured, `Suriname` as the neighbour) is not forced into the frame;
        # a beat whose line names no country at all is left as authored.
        def _is_named(reg):
            n = _norm(reg)
            return n in named or n.split("|")[0] in named

        subjects = [r for r in pool if _is_named(r)]
        def _cue_at(t):
            hit = None
            for c in cues:
                if c["beat"] != bi:
                    continue
                if c["t0"] - 1e-6 <= t <= c["t1"] + 1e-6:
                    return c
                if c["t0"] <= t:
                    hit = c
            return hit

        did = []
        pools = []
        for m in moves:
            t_key = tb["t0"] + float(m[0])
            cue = _cue_at(t_key)
            key_named = {_norm(r) for r in named_regions(cue["cap"], voc)} if cue else set()
            subs = [r for r in pool
                    if key_named and (lambda n: n in key_named or n.split("|")[0] in key_named)(_norm(r))] \
                or subjects
            boxes = []
            c = cam.at(t_key)
            for reg in subs:
                bb = _region_frame_bbox(reg, c)
                if bb is None:
                    continue
                if _fit_hd(bb, c) > FIT_MAX_HD:
                    continue
                boxes.append(bb)
            if not boxes:
                continue
            ub = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                  max(b[2] for b in boxes), max(b[3] for b in boxes))
            pools.append((m, ub, c))
        if not pools:
            continue
        # each key is framed for the countries *that clause* names — `Belgium is
        # close behind` opens on Belgium, `Switzerland and Germany come up short`
        # pulls out to the pair. One field for the whole beat made the Belgian
        # moment a map of Europe with a small gold Belgium on it.
        auth = [float(m[3]) for m in moves]
        lo_a, hi_a = min(auth), max(auth)
        for m, ub, c in pools:
            floor = max(float(m[3]), _fit_hd(ub, c))
            if floor > FIT_MAX_HD:
                continue
            old = float(m[3])
            rel = ((old - lo_a) / (hi_a - lo_a)) if hi_a - lo_a > 1e-6 else 0.0
            new_hd = floor * (1.0 + FIT_SPAN * rel)
            if new_hd <= old + 0.02:
                continue
            lon, lat = _centre_for(ub, float(m[1]), float(m[2]), new_hd)
            did.append([round(old, 1), round(new_hd, 1)])
            m[1], m[2], m[3] = round(lon, 4), round(lat, 4), round(new_hd, 2)
        if did:
            log.append({"rule": "frame:fit", "beat": b.get("id"),
                        "subjects": sorted({str(s) for s in pool})[:4],
                        "keys": did})


def pass_first_frame(story, tl, log):
    """The hook is on the first frame: lit country, name, caption at 0.00 s.

    2026-11-19 (france_brazil 0.00 s): the episode opened on a bare plate for a
    fifth of a second — the fill began at 0.25 s and the first name at 0.30 s,
    while the voice had already started. The first beat's subject fill and its
    first name now start at 0.
    """
    import comp
    if not story["beats"]:
        return
    watched = False
    b, tb = story["beats"][0], tl["beats"][0]
    # the timeline starts at the first word (0.08 s), so a window authored at
    # 0 in the beat is 0.08 on the clock: the hook is pulled to absolute 0
    t0 = float(tb["t0"])
    for f in (b.get("plate") or {}).get("fills") or []:
        if float(f.get("a", 0)) > -0.001:
            f["a"] = round(-t0, 3)
            f["ease"] = 0.0
            f["wipe"] = 0          # an explicit pop is FILL_EASE's own exception
            watched = True
    first = [ov for ov in (b.get("overlays") or [])
             if ov.get("kind") in ("label", "capital", "number", "chip", "display")
             and not ov.get("_culled")]
    if first:
        first.sort(key=lambda o: float(o.get("a") or 0))
        if float(first[0].get("a") or 0) > -0.001:
            first[0]["a"] = round(-t0, 3)
            watched = True
    if watched:
        log.append({"rule": "first:frame", "beat": b.get("id")})


def compile_story(story, tl):
    cfg = story.get("autodirect", True)
    if cfg is False:
        return story
    cfg = cfg if isinstance(cfg, dict) else {}
    if story.get("_autodirect") is not None:
        # a compiled story is final: compiling twice doubles every device the
        # passes add (a doubled `stage:hold_device` list is how this was found)
        return story
    s = copy.deepcopy(story)
    if len(s.get("beats") or []) != len(tl.get("beats") or []):
        return s
    log = []
    import stage
    if cfg.get("stage", True):
        stage.compile_stage_pre(s, tl, log)
    if cfg.get("numbers", True):
        pass_number_context(s, tl, log)
    if cfg.get("headers", True):
        # Before the gap / stage passes: a beat whose opening was carried by a
        # duplicate header must look bare to them, so they can carry its opening
        # with something the map does not already say.
        pass_header_dedupe(s, tl, log)
    if cfg.get("crowds", True):
        pass_crowd_handoff(s, tl, log)
    if cfg.get("cover", True):
        pass_cover(s, tl, log)
    if cfg.get("labels", True):
        pass_label_dup(s, tl, log)
    if cfg.get("gaps", True):
        pass_gap_carry(s, tl, log)
    if cfg.get("events", True):
        pass_event_gap(s, tl, log)
    if cfg.get("props", True):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # ggt_template
        import premium_props
        premium_props.pass_props(s, tl, log)
    if cfg.get("frame_fit", True):
        # Before the stage passes: they seat (or drop) every name against the
        # camera, so the camera has to be final first. `Spain` was dropped for a
        # seat under the caption band at hd 7 s and stayed gone after the fit
        # widened the shot to hd 20.
        pass_frame_fit(s, tl, log)
    if cfg.get("stage", True):
        stage.compile_stage_post(s, tl, log)
    if cfg.get("number_clear", True):
        import number_clear
        number_clear.pass_number_clear(s, tl, log)
    if cfg.get("linework", True):
        pass_linework(s, tl, log)
    if cfg.get("ease"):
        pass_ease(s, tl, log)
    if cfg.get("stage", True):
        # staging defaults (wipe / count / reveal / station labels / pid hold)
        # first, so the stagecraft persist + occlusion passes see the result
        pass_stage(s, tl, log)
        import stagecraft
        stagecraft.pass_persist(s, tl, log)
    if cfg.get("occlusion", True):
        import stagecraft
        stagecraft.pass_occlusion(s, tl, log)

    if cfg.get("stage", True):
        pass_tag_cleanup(s, tl, log)
    if cfg.get("stage", True):
        # last word on the frame: whatever the occlusion pass took out, no
        # stretch may be left plate-and-caption only
        import stage
        stage.pass_cut_lead(s, tl, log)
        pass_figure_agree(s, tl, log)
        stage.pass_no_empty(s, tl, log)
    # last, on the finished set of devices: a pass that adds names (no_empty,
    # event tags, gap carry) can still land one over another, and a camera key
    # is only final once the beats are timed
    if cfg.get("say_sync", True):
        pass_say_sync(s, tl, log)
    if cfg.get("named_lit", True):
        pass_named_lit(s, tl, log)
    if cfg.get("arrive", True):
        pass_arrive(s, tl, log)
    if cfg.get("land", True):
        pass_land_lock(s, tl, log)
    if cfg.get("chip_single", True):
        pass_chip_single(s, tl, log)
    # last on the fills: everything above may add one (cover, gaps, stage layer,
    # named_lit), and the continuity pass owns colour and stacking
    if cfg.get("fill_continuity", True):
        pass_fill_continuity(s, tl, log)
    if cfg.get("first_frame", True):
        pass_first_frame(s, tl, log)
    if cfg.get("label_dedupe", True):
        pass_label_dedupe(s, tl, log)
    if cfg.get("density", True):
        pass_density(s, tl, log)
    # A pass that runs mid-compile (stage.no_empty asks the planner where the
    # frame is bare) leaves comp._PLAN built from a half-compiled story. The
    # objects are mutated in place, so the identity check would happily reuse it:
    # france_brazil's `Belgium` tag kept the screen seat it had before the land
    # pass gave it a region. Drop it so the first real layout rebuilds.
    try:
        import comp
        comp._PLAN_FOR = None
        comp._PLAN.clear()
        comp._MEASURE_LOCK.clear()
    except Exception:                                             # noqa: BLE001
        pass
    s["_autodirect"] = log
    return s
