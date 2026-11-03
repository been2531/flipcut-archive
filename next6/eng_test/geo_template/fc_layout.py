"""fc_layout — analytic placement solver at spec-load time (lean pipeline C1).

Runs inside fc_spec.load() after actors exist: greedy non-overlapping screen boxes inside fc_place.SAFE,
min on-screen life 1.0 s, writes country/<slug>/ggt/qc/layout.json keyed by spec + words hash."""
import hashlib
import json
import math
import os
import re

import numpy as np

from fc_constants import W, H

SAFE = (max(48, round(0.05 * 1080)), round(0.065 * 1920), min(1032, round(0.95 * 1080)), 1060)

_SAMPLE_DT = 0.25
_MIN_LIFE = 1.0
_FONT_FLOOR = 36
_PRI = {"caption": 0, "bignum": 1, "label": 2, "cutout": 3, "icon": 4, "other": 5}

DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
RADII = (0, 48, 96, 144)


def _hash_key(spec_path, here):
    parts = [open(spec_path, "rb").read()]
    wp = os.path.join(here, "tts", "words.json")
    if os.path.exists(wp):
        parts.append(open(wp, "rb").read())
    lp = os.path.join(here, "lines.json")
    if os.path.exists(lp):
        parts.append(open(lp, "rb").read())
    return hashlib.sha1(b"".join(parts)).hexdigest()[:16]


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
    """Screen LTRB for a text-like actor at t (leader excluded)."""
    import skia
    n = type(a).__name__
    ox, oy = off[0], off[1]
    if n == "CountryLabel":
        from gt import _pos
        x, y = _pos(a.pos, view, t)
        x += ox
        y += oy
        tw = a.tw
        cap = a.cap
        return (x - tw / 2 - 8, y - cap * 0.2, x + tw / 2 + 8, y + cap * 1.1)
    if n == "BigNum":
        from gt import _pos
        x, y = _pos(a.pos, view, t)
        x += ox
        y += oy
        txt = a.txt(t) if callable(a.txt) else a.txt
        f = skia.Font(skia.Typeface(None), a.size)
        try:
            import ggt_kit as K
            f = skia.Font(K._tf("Roboto", 900), a.size)
        except Exception:
            pass
        w = f.measureText(str(txt))
        h = a.size * 1.1
        return (x - w / 2 - 6, y - h * 0.5, x + w / 2 + 6, y + h * 0.5)
    if isinstance(getattr(a, "label", None), dict) and a.label.get("text"):
        lab = a.label
        sz = lab.get("size", 38)
        f = skia.Font(skia.Typeface(None), sz)
        w = f.measureText(lab["text"])
        x, y = lab.get("x", W // 2), lab.get("y", H // 2)
        return (x - w / 2 - 10, y - sz * 0.6, x + w / 2 + 10, y + sz * 0.5)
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


def _boxes(a, ep, off=(0, 0)):
    boxes = []
    t0 = float(a.t0 if isinstance(a.t0, (int, float)) else a.t0)
    t1 = float(a.t1 if isinstance(a.t1, (int, float)) else a.t1)
    if t1 - t0 < _MIN_LIFE:
        t1 = t0 + _MIN_LIFE
    ts = np.arange(t0, t1 + 1e-6, _SAMPLE_DT)
    for t in ts:
        view = ep.cam(t)[1]
        b = _text_box(a, view, t, off) or _sprite_box(a, view, t, off)
        if b:
            boxes.append(b)
    if not boxes:
        return None
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    return (x0, y0, x1, y1)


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


def _candidates(anchor_off):
    ox, oy = anchor_off
    for r in RADII:
        for dx, dy in DIRS:
            if r == 0 and (dx, dy) != (1, 0):
                continue
            yield (ox + dx * r, oy + dy * r)


def _caption_boxes(ep, caps):
    import fc_capgate as CG
    out = []
    for c in caps or []:
        if isinstance(c, dict) and c.get("text"):
            out.append(("caption", CG.caption_box(c["text"]), c.get("start", 0), c.get("end", 1e9)))
    return out


def solve(ep, caps=None, here=None, spec_path=None, W=W, H=H, log=None):
    """Place text-like actors; mutates actor.off and optionally t0/t1. Returns layout report dict."""
    log = log or print
    placed = []
    dropped = []
    caps = caps or list(getattr(ep, "caps", []) or [])
    for _tag, box, _t0, _t1 in _caption_boxes(ep, caps):
        placed.append(("caption", box))

    actors = []
    import fc_keepout as KO
    for a in ep.actors:
        if KO.kind(a) == "text" or type(a).__name__ in ("Cutout", "FadeCut", "FlagBadge", "Icon"):
            actors.append(a)
    actors.sort(key=lambda a: (_actor_priority(a), getattr(a, "t0", 0)))

    layout = {"actors": [], "dropped": [], "key": None}
    for a in actors:
        pri = _actor_priority(a)
        o0 = list(getattr(a, "off", (0, 0)) or (0, 0))
        best = None
        for cand in _candidates(o0):
            box = _boxes(a, ep, cand)
            if box is None:
                continue
            if not _in_safe(box):
                continue
            if any(_intersects(box, p[1]) for p in placed):
                continue
            dist = math.hypot(cand[0] - o0[0], cand[1] - o0[1])
            if best is None or dist < best[0]:
                best = (dist, list(cand), box)
        if best:
            a.off = best[1]
            placed.append((type(a).__name__, best[2]))
            layout["actors"].append(dict(type=type(a).__name__, txt=getattr(a, "txt", ""), off=a.off))
        else:
            if pri >= _PRI["cutout"] and hasattr(a, "t1"):
                dropped.append(type(a).__name__)
                a.t1 = a.t0
                log(f"[fc_layout] dropped decorative {type(a).__name__} (no non-overlap slot)")
            elif hasattr(a, "cap") and a.cap > _FONT_FLOOR:
                a.cap = max(_FONT_FLOOR, a.cap * 0.85)
                layout["actors"].append(dict(type=type(a).__name__, shrunk=True, cap=a.cap))
            else:
                layout["actors"].append(dict(type=type(a).__name__, warn="unplaced"))

        t0 = float(a.t0 if isinstance(a.t0, (int, float)) else a.t0)
        t1 = float(a.t1 if isinstance(a.t1, (int, float)) else a.t1)
        if t1 - t0 < _MIN_LIFE:
            a.t1 = t0 + _MIN_LIFE

    for a in actors:
        if _actor_priority(a) <= _PRI["label"]:
            try:
                from fc_place import suggest as place_refine
                off, cost, ov = place_refine(ep, a, n=3, step=60)
                if off and ov < 0.12:
                    a.off = off
            except Exception:
                pass

    if here and spec_path:
        key = _hash_key(spec_path, here)
        layout["key"] = key
        qc = os.path.join(here, "qc")
        os.makedirs(qc, exist_ok=True)
        json.dump(layout, open(os.path.join(qc, "layout.json"), "w"), indent=1)
    layout["dropped"] = dropped
    return layout
