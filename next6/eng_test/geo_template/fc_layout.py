"""fc_layout — analytic placement solver at spec-load time (lean pipeline C1)."""
import hashlib
import json
import math
import os

import numpy as np

from fc_constants import W, H

SAFE = (max(48, round(0.05 * 1080)), round(0.065 * 1920), min(1032, round(0.95 * 1080)), 1060)

_SAMPLE_DT = 0.25
_MIN_LIFE = 1.0
_FONT_FLOOR = 36
_PRI = {"caption": 0, "bignum": 1, "label": 2, "cutout": 3, "icon": 4, "other": 5}

DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
RADII = (0, 48, 96, 144, 220, 320)


def _hash_key(spec_path, here):
    parts = [open(spec_path, "rb").read()]
    wp = os.path.join(here, "tts", "words.json")
    if os.path.exists(wp):
        parts.append(open(wp, "rb").read())
    lp = os.path.join(here, "lines.json")
    if os.path.exists(lp):
        parts.append(open(lp, "rb").read())
    return hashlib.sha1(b"".join(parts)).hexdigest()[:16]


def _actor_id(a):
    return (type(a).__name__, getattr(a, "txt", None) or getattr(a, "tag", None) or id(a))


def _life(a):
    t0 = float(a.t0 if isinstance(a.t0, (int, float)) else a.t0)
    t1 = float(a.t1 if isinstance(a.t1, (int, float)) else a.t1)
    if t1 - t0 < _MIN_LIFE:
        t1 = t0 + _MIN_LIFE
    return t0, t1


def _times_overlap(t0a, t1a, t0b, t1b):
    return max(t0a, t0b) + 0.05 < min(t1a, t1b)


def _actor_priority(a):
    import fc_keepout as KO
    n = type(a).__name__
    if n == "BigNum":
        return _PRI["bignum"]
    if n == "CountryLabel":
        return _PRI["label"]
    if n in ("Cutout", "FadeCut", "WipeCut", "RadialCut", "FlagFill"):
        return _PRI["cutout"]
    if n in ("Icon", "Prop", "FlagBadge", "NoSign"):
        return _PRI["icon"]
    if KO.kind(a) == "text":
        return _PRI["label"]
    return _PRI["other"]


def _text_box(a, view, t, off=(0, 0)):
    import skia
    n = type(a).__name__
    ox, oy = off[0], off[1]
    if n == "CountryLabel":
        from gt import _pos
        x, y = _pos(a.pos, view, t)
        x += ox
        y += oy
        try:
            from fc_constants import lean_map_labels
            if lean_map_labels():
                import fc_lean_label as LL
                return LL.text_bounds_country_label(a, x, y)
        except Exception:
            pass
        return (x - a.tw / 2 - 10, y - a.cap * 0.25, x + a.tw / 2 + 10, y + a.cap * 1.15)
    if n == "BigNum":
        from gt import _pos
        x, y = _pos(a.pos, view, t)
        x += ox
        y += oy
        txt = a.txt(t) if callable(a.txt) else a.txt
        try:
            import ggt_kit as K
            f = skia.Font(K._tf("Roboto", 900), a.size)
        except Exception:
            f = skia.Font(skia.Typeface(None), a.size)
        w = f.measureText(str(txt))
        h = a.size * 1.15
        pad = 8
        try:
            from fc_constants import lean_map_labels
            if lean_map_labels():
                import fc_lean_label as LL
                pad = LL.stroke_width(a.size) + 10
        except Exception:
            pass
        return (x - w / 2 - pad, y - h * 0.55 - pad * 0.5, x + w / 2 + pad, y + h * 0.55 + pad * 0.5)
    if isinstance(getattr(a, "label", None), dict) and a.label.get("text"):
        lab = a.label
        sz = lab.get("size", 38)
        try:
            import ggt_kit as K
            f = skia.Font(K._tf("Fredoka", 700), sz)
        except Exception:
            f = skia.Font(skia.Typeface(None), sz)
        w = f.measureText(lab["text"])
        x, y = lab.get("x", W // 2), lab.get("y", H // 2)
        pad = 12
        try:
            from fc_constants import lean_map_labels
            if lean_map_labels():
                import fc_lean_label as LL
                return LL.text_bounds_cx_cy(f, lab["text"], x, y)
        except Exception:
            pass
        return (x - w / 2 - pad, y - sz * 0.65, x + w / 2 + pad, y + sz * 0.55)
    return None


def _sprite_box(a, view, t, off=(0, 0)):
    sz = getattr(a, "size", None)
    if isinstance(sz, dict):
        px = float(sz.get("k_close", sz.get("k", 80)))
    elif isinstance(sz, (int, float)):
        px = float(sz)
    else:
        px = 80.0
    from gt import _pos
    pos = getattr(a, "pos", None) or getattr(a, "at", None)
    if pos is None:
        return None
    x, y = _pos(pos, view, t)
    x += off[0]
    y += off[1]
    r = px * 0.5
    return (x - r, y - r, x + r, y + r)


def _box_at(a, ep, off, t):
    view = ep.cam(t)[1]
    return _text_box(a, view, t, off) or _sprite_box(a, view, t, off)


def _union_box_over_life(a, ep, off):
    t0, t1 = _life(a)
    ts = np.arange(t0, t1 + 1e-6, _SAMPLE_DT)
    boxes = []
    for t in ts:
        b = _box_at(a, ep, off, t)
        if b:
            boxes.append(b)
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def _in_safe(box):
    x0, y0, x1, y1 = box
    sx0, sy0, sx1, sy1 = SAFE
    if x0 < sx0 or y0 < sy0 or x1 > sx1 or y1 > sy1:
        return False
    if y0 > 1060 and y1 > 1060:
        return True
    if x1 > 960 and 700 <= y0 <= 1500:
        return False
    return True


def _intersects(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def _caption_rects(ep, caps, t):
    import fc_capgate as CG
    out = []
    for c in caps or []:
        if not isinstance(c, dict) or not c.get("text"):
            continue
        if c.get("start", 1e9) - 0.02 <= t < c.get("end", -1) + 0.06:
            out.append(CG.caption_box(c["text"]))
    try:
        import fc_capgate as CG2
        out.append(CG2.SHORTS_CC)
    except Exception:
        pass
    return out


def _hits_caption(a, ep, off, caps, t0, t1, other_a=None):
    t0o, t1o = _life(other_a) if other_a else (t0, t1)
    tm = max(t0, t0o) + 0.5 * (min(t1, t1o) - max(t0, t0o))
    b = _box_at(a, ep, off, tm)
    if not b:
        return False
    for r in _caption_rects(ep, caps, tm):
        if _intersects(b, r):
            return True
    return False


def _collides(a, ep, off, placed, caps):
    t0, t1 = _life(a)
    for p in placed:
        if not _times_overlap(t0, t1, p["t0"], p["t1"]):
            continue
        tm = 0.5 * (max(t0, p["t0"]) + min(t1, p["t1"]))
        ba = _box_at(a, ep, off, tm)
        bb = _box_at(p["actor"], ep, p["off"], tm)
        if ba and bb and _intersects(ba, bb):
            return True
    if _hits_caption(a, ep, off, caps, t0, t1):
        return True
    ub = _union_box_over_life(a, ep, off)
    if ub and not _in_safe(ub):
        return True
    return False


def _candidates(anchor_off):
    ox, oy = anchor_off
    for r in RADII:
        for dx, dy in DIRS:
            if r == 0 and (dx, dy) != (1, 0):
                continue
            yield (ox + dx * r, oy + dy * r)


def apply_cached(actors, cached):
    """Restore actor.off from layout.json (same key). Returns True if all matched."""
    by = {(x.get("type"), x.get("txt")): x for x in cached.get("actors", []) if x.get("off")}
    ok = 0
    for a in actors:
        k = (type(a).__name__, getattr(a, "txt", ""))
        if k in by:
            a.off = list(by[k]["off"])
            ok += 1
    return ok > 0


def solve(ep, caps=None, here=None, spec_path=None, W=W, H=H, log=None, force=False):
    log = log or (lambda *a, **k: None)
    caps = caps or list(getattr(ep, "caps", []) or [])
    actors = []
    import fc_keepout as KO
    for a in ep.actors:
        if KO.kind(a) == "text" or type(a).__name__ in ("Cutout", "FadeCut", "FlagBadge", "Icon", "BigNum"):
            actors.append(a)
    actors.sort(key=lambda a: (_actor_priority(a), getattr(a, "t0", 0)))

    layout_path = os.path.join(here, "qc", "layout.json") if here else None
    key = _hash_key(spec_path, here) if (here and spec_path) else None
    if layout_path and key and not force and os.environ.get("FC_FORCE_LAYOUT") != "1":
        if os.path.exists(layout_path):
            try:
                cached = json.load(open(layout_path))
                if cached.get("key") == key and apply_cached(actors, cached):
                    cached["cached_hit"] = True
                    return cached
            except Exception:
                pass

    placed = []
    layout = {"actors": [], "dropped": [], "key": key}
    for a in actors:
        pri = _actor_priority(a)
        o0 = list(getattr(a, "off", (0, 0)) or (0, 0))
        t0, t1 = _life(a)
        best = None
        for cand in _candidates(o0):
            off = list(cand)
            if _collides(a, ep, off, placed, caps):
                continue
            ub = _union_box_over_life(a, ep, off)
            if ub is None or not _in_safe(ub):
                continue
            dist = math.hypot(cand[0] - o0[0], cand[1] - o0[1])
            if best is None or dist < best[0]:
                best = (dist, off)
        if best:
            a.off = best[1]
            placed.append(dict(actor=a, t0=t0, t1=t1, off=a.off))
            layout["actors"].append(dict(type=type(a).__name__, txt=getattr(a, "txt", ""), off=a.off))
        elif pri >= _PRI["cutout"]:
            a.t1 = a.t0
            layout["dropped"].append(type(a).__name__)
        elif type(a).__name__ == "BigNum":
            layout["actors"].append(dict(type=type(a).__name__, txt=getattr(a, "txt", ""), warn="unplaced_bignum"))
        elif hasattr(a, "cap") and a.cap > _FONT_FLOOR and type(a).__name__ != "CountryLabel":
            a.cap = max(_FONT_FLOOR, a.cap * 0.88)
            layout["actors"].append(dict(type=type(a).__name__, txt=getattr(a, "txt", ""), shrunk=True, cap=a.cap))
        else:
            layout["actors"].append(dict(type=type(a).__name__, txt=getattr(a, "txt", ""), warn="unplaced"))
        a.t1 = max(a.t1, a.t0 + _MIN_LIFE)

    for a in actors:
        if _actor_priority(a) > _PRI["label"]:
            continue
        o_before = list(getattr(a, "off", (0, 0)) or (0, 0))
        try:
            from fc_place import suggest as place_refine
            res = place_refine(ep, a, n=3, step=60)
            if not res:
                continue
            off, cost, ov = res
            if off and ov < 0.12:
                trial = list(off)
                others = [p for p in placed if p.get("actor") is not a]
                if not _collides(a, ep, trial, others, caps):
                    a.off = trial
                else:
                    a.off = o_before
        except Exception:
            pass
        p = next((p for p in placed if p.get("actor") is a), None)
        if p:
            p["off"] = a.off

    if layout_path and key:
        os.makedirs(os.path.dirname(layout_path), exist_ok=True)
        json.dump(layout, open(layout_path, "w"), indent=1)
    return layout
