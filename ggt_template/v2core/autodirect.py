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


def compile_story(story, tl):
    cfg = story.get("autodirect", True)
    if cfg is False:
        return story
    cfg = cfg if isinstance(cfg, dict) else {}
    s = copy.deepcopy(story)
    if len(s.get("beats") or []) != len(tl.get("beats") or []):
        return s
    log = []
    import stage
    if cfg.get("stage", True):
        stage.compile_stage_pre(s, tl, log)
    if cfg.get("numbers", True):
        pass_number_context(s, tl, log)
    if cfg.get("crowds", True):
        pass_crowd_handoff(s, tl, log)
    if cfg.get("cover", True):
        pass_cover(s, tl, log)
    if cfg.get("labels", True):
        pass_label_dup(s, tl, log)
    if cfg.get("gaps", True):
        pass_gap_carry(s, tl, log)
    if cfg.get("props", True):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # ggt_template
        import premium_props
        premium_props.pass_props(s, tl, log)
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
        # last word on the frame: whatever the occlusion pass took out, no
        # stretch may be left plate-and-caption only
        import stage
        stage.pass_no_empty(s, tl, log)
    s["_autodirect"] = log
    return s
