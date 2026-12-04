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
_MAX_LINGER = 0.22
_MAX_LINGER_LABEL = 0.12
_FONT_FLOOR = 36
_HERO_SPLINE_TYPES = frozenset({"GlowSplineFX", "ClipGlowSplineFX"})


class LayoutSolveError(RuntimeError):
    pass


def _is_hero_spline_fx(a):
    n = type(a).__name__
    if n in _HERO_SPLINE_TYPES or (n.endswith("FX") and hasattr(a, "spline")):
        return True
    tag = str(getattr(a, "tag", "") or "")
    if tag in ("date_line", "gap", "gapfx") or "gap" in tag.lower():
        return True
    return False


def _cap_px(a):
    if not hasattr(a, "cap"):
        return None
    c = float(a.cap)
    if type(a).__name__ == "CountryLabel" or c > 1.5:
        return c
    return c * H


def _shrink_until_fits_safe(a, ep, off):
    sx1 = SAFE[2]
    for _ in range(10):
        ub = _union_box_over_life(a, ep, off)
        if ub is None or ub[2] <= sx1:
            return off
        if hasattr(a, "size"):
            a.size = max(_FONT_FLOOR, float(a.size) * 0.9)
        elif hasattr(a, "cap"):
            px = _cap_px(a)
            if px is None:
                break
            _set_cap_px(a, max(_FONT_FLOOR, px * 0.9))
        else:
            break
    return off


def _set_cap_px(a, px):
    if type(a).__name__ == "CountryLabel" or float(getattr(a, "cap", 0)) > 1.5:
        a.cap = float(px)
    else:
        a.cap = float(px) / H


def _actor_off(a):
    o = getattr(a, "off", (0, 0)) or (0, 0)
    return list(o) if isinstance(o, (list, tuple)) else [0, 0]
_PRI = {"caption": 0, "bignum": 1, "label": 2, "cutout": 3, "icon": 4, "other": 5}

DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
RADII = (0, 48, 96, 144, 220, 320)


def _solver_code_hash():
    here = os.path.dirname(os.path.abspath(__file__))
    h = hashlib.sha1()
    for fn in ("fc_layout.py", "fc_place.py", "fc_keepout.py"):
        p = os.path.join(here, fn)
        if os.path.exists(p):
            h.update(open(p, "rb").read())
    return h.hexdigest()[:12]


def _hash_key(spec_path, here):
    parts = [open(spec_path, "rb").read(), _solver_code_hash().encode()]
    wp = os.path.join(here, "tts", "words.json")
    if os.path.exists(wp):
        parts.append(open(wp, "rb").read())
    lp = os.path.join(here, "lines.json")
    if os.path.exists(lp):
        parts.append(open(lp, "rb").read())
    return hashlib.sha1(b"".join(parts)).hexdigest()[:16]


def _layout_id(a):
    return int(getattr(a, "layout_id", id(a) % 10_000_000))


def _cache_key(a):
    return _layout_id(a)


def _layout_entry(a):
    ent = dict(layout_id=_layout_id(a), type=type(a).__name__, txt=getattr(a, "txt", ""), off=list(getattr(a, "off", (0, 0)) or (0, 0)))
    ent["t0"] = float(a.t0 if isinstance(a.t0, (int, float)) else a.t0)
    ent["t1"] = float(a.t1 if isinstance(a.t1, (int, float)) else a.t1)
    if hasattr(a, "cap"):
        ent["cap"] = float(getattr(a, "cap", 0))
    if hasattr(a, "size") and isinstance(getattr(a, "size", None), (int, float)):
        ent["size"] = float(a.size)
    lab = getattr(a, "label", None)
    if isinstance(lab, dict) and lab.get("text"):
        ent["label"] = dict(text=lab["text"], x=lab.get("x"), y=lab.get("y"), size=lab.get("size"))
    return ent


def _apply_layout_entry(a, ent):
    if ent.get("off"):
        a.off = list(ent["off"])
    if ent.get("t0") is not None:
        a.t0 = float(ent["t0"])
    t0 = float(a.t0 if isinstance(a.t0, (int, float)) else a.t0)
    if ent.get("t1") is not None:
        a.t1 = float(ent["t1"])
    t0, t1 = _life(a)
    a.t0, a.t1 = t0, t1
    if ent.get("cap") is not None and hasattr(a, "cap"):
        a.cap = float(ent["cap"])
    if ent.get("size") is not None and hasattr(a, "size"):
        a.size = float(ent["size"])
    lab = getattr(a, "label", None)
    if isinstance(lab, dict) and isinstance(ent.get("label"), dict):
        for k in ("x", "y", "size"):
            if ent["label"].get(k) is not None:
                lab[k] = ent["label"][k]


def _leader_line_box(a, view, t, width=14):
    if type(a).__name__ != "CountryLabel" or not getattr(a, "leader", None):
        return None
    from gt import _pos
    x, y = _pos(a.pos, view, t)
    x += getattr(a, "off", (0, 0))[0]
    y += getattr(a, "off", (0, 0))[1]
    try:
        (sx, sy), (cx, cy), (tx, ty) = a._arrow_path(x, y, view, t)
    except Exception:
        return None
    xs, ys = [sx, cx, tx], [sy, cy, ty]
    pad = width
    return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


def _spline_obstacle_box(a, ep, view, t):
    if not hasattr(a, "spline"):
        return None
    try:
        import skia
        import ggt_sprites as GS
        dt = t - float(a.t0)
        u = GS._ee(max(0.0, min(1.0, dt / max(getattr(a, "grow", 0.65), 0.01))))
        pa = a.spath(view, t, a.spline)
        pm = skia.PathMeasure(pa, False)
        ln = float(pm.getLength()) * u
        pts = []
        for i in range(25):
            pos = pm.getPosTan(ln * i / 24.0)
            if pos:
                pts.append((float(pos[0].x()), float(pos[0].y())))
        if not pts:
            return None
        margin = max(10.0, float(getattr(a, "glow_w", 18)) * 0.35 + float((getattr(a, "halo", None) or {}).get("width", 0)) * 0.25 + 8.0)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)
    except Exception:
        return None


def _gfx_obstacle_box(a, ep, view, t):
    n = type(a).__name__
    if n == "GlowSplineFX" or hasattr(a, "spline"):
        b = _spline_obstacle_box(a, ep, view, t)
        if b:
            return b
    if n in ("FlagBadge", "Icon", "Prop", "NoSign"):
        return _sprite_box(a, view, t, getattr(a, "off", (0, 0)))
    if n == "CountryLabel" and getattr(a, "leader", None):
        return _leader_line_box(a, view, t)
    return _sprite_box(a, view, t, getattr(a, "off", (0, 0)))


def _obstacle_hits(a, ep, off, t, obstacles, caps):
    ba = _box_at(a, ep, off, t)
    if not ba:
        return False
    t0, t1 = _life(a)
    for ob in obstacles:
        ot0, ot1 = ob["t0"], ob["t1"]
        if not _times_overlap(t0, t1, ot0, ot1):
            continue
        bb = ob["box_fn"](t)
        if bb and _intersects(ba, bb):
            return True
    return False


def _actor_id(a):
    return (type(a).__name__, getattr(a, "txt", None) or getattr(a, "tag", None) or id(a))


def _beat_end(a):
    be = getattr(a, "beat_end", None)
    if be is None:
        return None
    return float(be if isinstance(be, (int, float)) else be)


def _life(a, respect_beat=True):
    t0 = float(a.t0 if isinstance(a.t0, (int, float)) else a.t0)
    t1 = float(a.t1 if isinstance(a.t1, (int, float)) else a.t1)
    if t1 - t0 < _MIN_LIFE:
        t1 = t0 + _MIN_LIFE
    be = _beat_end(a) if respect_beat else None
    if be is not None:
        max_l = _MAX_LINGER_LABEL if type(a).__name__ == "CountryLabel" else _MAX_LINGER
        linger_cap = be + max_l
        if t1 > linger_cap and (linger_cap - t0) >= _MIN_LIFE * 0.85:
            t1 = linger_cap
    return t0, t1


def _is_flag_cutout(a):
    return type(a).__name__ == "Cutout" and getattr(a, "tex", None) is not None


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


def _clamp_off_into_safe(a, ep, off, label_xy=None):
    trial = list(off)
    lab = getattr(a, "label", None)
    _lab_restore = None
    if label_xy and isinstance(lab, dict):
        _lab_restore = (lab.get("x"), lab.get("y"))
        lab["x"], lab["y"] = label_xy[0], label_xy[1]
    try:
        for dy in (0, -40, -80, -120, -160, -200, -280, -360, 40, 80):
            for dx in (0, -60, 60, -120, 120, -180, 180):
                trial = [off[0] + dx, off[1] + dy]
                ub = _union_box_over_life(a, ep, trial)
                if ub and _in_safe(ub):
                    return trial
        return list(off)
    finally:
        if _lab_restore is not None:
            lab["x"], lab["y"] = _lab_restore


def _label_clear_of_splines(ep, a, off, lxy, t_mid):
    view = ep.cam(t_mid)[1]
    tb = _text_box(a, view, t_mid, off)
    if lxy and isinstance(getattr(a, "label", None), dict):
        lab = a.label
        ox, oy = lab.get("x"), lab.get("y")
        lab["x"], lab["y"] = lxy[0], lxy[1]
        tb = _text_box(a, view, t_mid, off) or tb
        lab["x"], lab["y"] = ox, oy
    if not tb:
        return True
    for sp in ep.actors:
        if not hasattr(sp, "spline") and type(sp).__name__ not in _HERO_SPLINE_TYPES and not _is_hero_spline_fx(sp):
            continue
        if not (float(sp.t0) <= t_mid <= float(sp.t1)):
            continue
        sb = _spline_obstacle_box(sp, ep, view, t_mid)
        if sb and _intersects(tb, sb):
            return False
    return True


def _sync_layout_entries(layout, actors, ep):
    by_id = {int(x["layout_id"]): x for x in layout.get("actors", []) if x.get("layout_id") is not None}
    pool = list(actors)
    for a in ep.actors:
        if a not in pool:
            pool.append(a)
    for a in pool:
        lid = _layout_id(a)
        ent = by_id.get(lid)
        if ent is None:
            ent = _layout_entry(a)
            layout.setdefault("actors", []).append(ent)
            by_id[lid] = ent
        else:
            ent.update(_layout_entry(a))


def _in_safe(box):
    x0, y0, x1, y1 = box
    sx0, sy0, sx1, sy1 = SAFE
    if x0 < sx0 or y0 < sy0 or x1 > sx1 or y1 > sy1:
        return False
    if y1 > sy1:
        return False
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


def _collides(a, ep, off, placed, caps, obstacles=None, label_xy=None):
    t0, t1 = _life(a)
    lab = getattr(a, "label", None)
    _lab_restore = None
    if label_xy is not None and isinstance(lab, dict):
        _lab_restore = (lab.get("x"), lab.get("y"))
        lab["x"], lab["y"] = label_xy[0], label_xy[1]
    try:
        return _collides_inner(a, ep, off, placed, caps, obstacles, t0, t1)
    finally:
        if _lab_restore is not None:
            lab["x"], lab["y"] = _lab_restore


def _collides_inner(a, ep, off, placed, caps, obstacles, t0, t1):
    for p in placed:
        if not _times_overlap(t0, t1, p["t0"], p["t1"]):
            continue
        tm = 0.5 * (max(t0, p["t0"]) + min(t1, p["t1"]))
        ba = _box_at(a, ep, off, tm)
        bb = _box_at(p["actor"], ep, p["off"], tm)
        if ba and bb and _intersects(ba, bb):
            return True
    if obstacles:
        for tm in (t0 + 0.35 * (t1 - t0), 0.5 * (t0 + t1), t0 + 0.65 * (t1 - t0)):
            if _obstacle_hits(a, ep, off, tm, obstacles, caps):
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


def _enforce_min_on_screen(actors, ep_actors=None, drop_ids=None):
    """Replay min hold + flag timing after cache hit or partial apply."""
    drop_ids = drop_ids or set()
    pool = list(actors)
    if ep_actors:
        for a in ep_actors:
            if a not in pool:
                pool.append(a)
    for a in pool:
        if _layout_id(a) in drop_ids:
            continue
        t0, t1 = _life(a)
        a.t0, a.t1 = t0, t1
        if _is_flag_cutout(a) and t1 - t0 < 1.0:
            a.t1 = max(t1, t0 + 1.0)


def apply_cached(actors, cached, ep_actors=None):
    """Restore layout.json fields (offsets, timing, caps, embedded label positions)."""
    by = {}
    for x in cached.get("actors", []):
        lid = x.get("layout_id")
        if lid is None:
            continue
        by[int(lid)] = x
    ok = 0
    for a in actors:
        k = _cache_key(a)
        if k in by:
            ent = by[k]
            _apply_layout_entry(a, ent)
            if ent.get("shrunk") and hasattr(a, "cap") and ent.get("cap") is not None:
                a.cap = float(ent["cap"])
            ok += 1
    drop_ids = {int(d["layout_id"]) for d in cached.get("dropped", []) if d.get("layout_id") is not None}
    if ep_actors and drop_ids:
        for a in ep_actors:
            if _layout_id(a) in drop_ids and not _is_hero_spline_fx(a):
                a.t1 = a.t0
    _enforce_min_on_screen(actors, ep_actors, drop_ids=drop_ids)
    return ok > 0


def spline_text_conflicts(ep, actors, sample_dt=0.35):
    """Return [(t, actor_name, spline_name)] when a glowing spline box hits readable text."""
    out = []
    splines = [a for a in ep.actors if hasattr(a, "spline") or type(a).__name__ in ("GlowSplineFX", "ClipGlowSplineFX")]
    texts = list(actors)
    for a in texts:
        t0, t1 = _life(a, respect_beat=False)
        for t in np.arange(t0, t1 + 1e-6, sample_dt):
            view = ep.cam(t)[1]
            tb = _text_box(a, view, t, getattr(a, "off", (0, 0)))
            if not tb:
                continue
            for sp in splines:
                if not (float(sp.t0) <= t <= float(sp.t1)):
                    continue
                sb = _spline_obstacle_box(sp, ep, view, t)
                if sb and _intersects(tb, sb):
                    out.append((round(t, 2), type(a).__name__, type(sp).__name__, getattr(a, "txt", "") or (a.label or {}).get("text", "")))
                    break
    return out


def solve(ep, caps=None, here=None, spec_path=None, W=W, H=H, log=None, force=False):
    log = log or (lambda *a, **k: None)
    try:
        return _solve_inner(ep, caps=caps, here=here, spec_path=spec_path, W=W, H=H, log=log, force=force)
    except LayoutSolveError:
        raise
    except Exception as e:
        raise LayoutSolveError(str(e)) from e


def _solve_inner(ep, caps=None, here=None, spec_path=None, W=W, H=H, log=None, force=False):
    log = log or (lambda *a, **k: None)
    caps = caps or list(getattr(ep, "caps", []) or [])
    actors = []
    import fc_keepout as KO
    for a in ep.actors:
        if KO.kind(a) == "text" or type(a).__name__ in ("Cutout", "FadeCut", "FlagBadge", "Icon", "BigNum"):
            actors.append(a)
        elif isinstance(getattr(a, "label", None), dict) and a.label.get("text"):
            if not _is_hero_spline_fx(a):
                actors.append(a)
    actors.sort(key=lambda a: (_actor_priority(a), getattr(a, "t0", 0)))
    obstacles = []
    for a in ep.actors:
        if a in actors:
            continue
        if _is_flag_cutout(a):
            t0, t1 = _life(a)

            def _flag_ob(t, actor=a):
                view = ep.cam(t)[1]
                return _sprite_box(actor, view, t, _actor_off(actor))

            obstacles.append(dict(actor=a, t0=t0, t1=t1, box_fn=_flag_ob))
            continue
        if KO.kind(a) != "gfx" and type(a).__name__ not in ("GlowSplineFX", "ClipGlowSplineFX", "FlagBadge", "Icon") and not _is_hero_spline_fx(a):
            continue
        t0, t1 = _life(a)

        def _box_fn(t, actor=a):
            view = ep.cam(t)[1]
            return _gfx_obstacle_box(actor, ep, view, t)

        obstacles.append(dict(actor=a, t0=t0, t1=t1, box_fn=_box_fn))
    for a in actors:
        if type(a).__name__ == "CountryLabel" and getattr(a, "leader", None):
            t0, t1 = _life(a)

            def _lb_fn(t, actor=a):
                view = ep.cam(t)[1]
                return _leader_line_box(actor, view, t)

            obstacles.append(dict(actor=a, t0=t0, t1=t1, box_fn=_lb_fn))

    layout_path = os.path.join(here, "qc", "layout.json") if here else None
    key = _hash_key(spec_path, here) if (here and spec_path) else None
    if layout_path and key and not force and os.environ.get("FC_FORCE_LAYOUT") != "1":
        if os.path.exists(layout_path):
            try:
                cached = json.load(open(layout_path))
                if cached.get("key") == key and apply_cached(actors, cached, ep_actors=ep.actors):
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
        lab = getattr(a, "label", None)
        label_cands = []
        if isinstance(lab, dict) and lab.get("text"):
            lx, ly = float(lab.get("x", W // 2)), float(lab.get("y", H // 2))
            txt_u = str(lab.get("text", "")).upper()
            if "DATE LINE" in txt_u:
                lab["size"] = max(int(lab.get("size", 46)), 52)
                for dx in (-240, -200, -160, 200, 240, -120, 120):
                    label_cands.append((lx + dx, ly - 60))
                    label_cands.append((lx + dx, ly + 40))
            elif "STRAIT" in txt_u:
                for dx in (-100, 100, 0):
                    for dy in (-120, -80, 80):
                        label_cands.append((lx + dx, ly + dy))
            for cand in _candidates((0, 0)):
                label_cands.append((lx + cand[0], ly + cand[1]))
        t_mid = 0.5 * (t0 + t1)
        best = None
        trials = [(list(c), None) for c in _candidates(o0)]
        trials += [(list(_actor_off(a)), xy) for xy in label_cands]
        for off, lxy in trials:
            if _collides(a, ep, off, placed, caps, obstacles=obstacles, label_xy=lxy):
                continue
            if lxy and not _label_clear_of_splines(ep, a, off, lxy, t_mid):
                continue
            ub = _union_box_over_life(a, ep, off)
            if ub is None or not _in_safe(ub):
                continue
            dist = math.hypot(off[0] - o0[0], off[1] - o0[1]) + (0 if not lxy else math.hypot(lxy[0] - lab.get("x", 0), lxy[1] - lab.get("y", 0)) * 0.5)
            if lxy and isinstance(lab, dict) and "DATE LINE" in str(lab.get("text", "")).upper():
                dist -= 200.0
            if best is None or dist < best[0]:
                best = (dist, off, lxy)
        if best:
            a.off = best[1]
            if best[2] and isinstance(lab, dict):
                lab["x"], lab["y"] = best[2][0], best[2][1]
            placed.append(dict(actor=a, t0=t0, t1=t1, off=_actor_off(a)))
            layout["actors"].append(_layout_entry(a))
        elif _is_hero_spline_fx(a):
            layout["actors"].append(_layout_entry(a) | dict(hero_fx=True))
        elif pri >= _PRI["cutout"]:
            if _is_flag_cutout(a):
                a.off = _actor_off(a)
                placed.append(dict(actor=a, t0=t0, t1=t1, off=_actor_off(a)))
                layout["actors"].append(_layout_entry(a))
            else:
                a.t1 = a.t0
                layout["dropped"].append(dict(layout_id=_layout_id(a), type=type(a).__name__, txt=getattr(a, "txt", "")))
        elif type(a).__name__ == "CountryLabel":
            a.off = _clamp_off_into_safe(a, ep, _actor_off(a))
            if hasattr(a, "cap"):
                for _ in range(8):
                    ub = _union_box_over_life(a, ep, a.off)
                    if ub and _in_safe(ub):
                        break
                    px = _cap_px(a)
                    if px is None:
                        break
                    _set_cap_px(a, max(_FONT_FLOOR, px * 0.92))
                    a.off = _clamp_off_into_safe(a, ep, a.off)
            a.off = _shrink_until_fits_safe(a, ep, a.off)
            placed.append(dict(actor=a, t0=t0, t1=t1, off=_actor_off(a)))
            layout["actors"].append(_layout_entry(a))
        elif type(a).__name__ == "BigNum":
            o0 = list(getattr(a, "off", (0, 0)) or (0, 0))
            best_bn = None
            for off in _candidates(o0):
                if _collides(a, ep, off, placed, caps, obstacles=obstacles):
                    continue
                ub = _union_box_over_life(a, ep, off)
                if ub is None or not _in_safe(ub):
                    continue
                if best_bn is None or math.hypot(off[0] - o0[0], off[1] - o0[1]) < best_bn[0]:
                    best_bn = (math.hypot(off[0] - o0[0], off[1] - o0[1]), off)
            if best_bn:
                a.off = best_bn[1]
                placed.append(dict(actor=a, t0=t0, t1=t1, off=_actor_off(a)))
                layout["actors"].append(_layout_entry(a))
            else:
                if hasattr(a, "size"):
                    for _ in range(6):
                        ub = _union_box_over_life(a, ep, _actor_off(a))
                        if ub and _in_safe(ub) and ub[2] <= SAFE[2]:
                            break
                        a.size = max(_FONT_FLOOR, float(a.size) * 0.9)
                placed.append(dict(actor=a, t0=t0, t1=t1, off=_actor_off(a)))
                layout["actors"].append(_layout_entry(a))
        elif hasattr(a, "cap") and a.cap > _FONT_FLOOR and type(a).__name__ != "CountryLabel":
            a.cap = max(_FONT_FLOOR, a.cap * 0.88)
            layout["actors"].append(dict(type=type(a).__name__, txt=getattr(a, "txt", ""), shrunk=True, cap=a.cap))
        else:
            layout["actors"].append(_layout_entry(a) | dict(warn="unplaced"))
        t0, t1 = _life(a)
        a.t0, a.t1 = t0, t1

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
                if not _collides(a, ep, trial, others, caps, obstacles=obstacles):
                    a.off = trial
                else:
                    a.off = o_before
        except Exception:
            pass
        p = next((p for p in placed if p.get("actor") is a), None)
        if p:
            p["off"] = a.off

    for p in placed:
        a = p.get("actor")
        if not _is_flag_cutout(a):
            continue
        off = list(p.get("off") or _actor_off(a))
        t0, t1 = _life(a)
        tm = 0.5 * (t0 + t1)
        for lp in placed:
            la = lp.get("actor")
            if type(la).__name__ != "CountryLabel":
                continue
            ba = _box_at(a, ep, off, tm)
            bb = _box_at(la, ep, lp.get("off") or _actor_off(la), tm)
            if not (ba and bb and _intersects(ba, bb)):
                continue
            for dx, dy in ((0, -56), (64, -56), (-64, -56), (0, -112), (96, -72), (-96, -72)):
                trial = [off[0] + dx, off[1] + dy]
                ba2 = _box_at(a, ep, trial, tm)
                if ba2 and bb and not _intersects(ba2, bb):
                    off = trial
                    break
        a.off = off
        p["off"] = off

    for p in placed:
        a = p.get("actor")
        if type(a).__name__ != "CountryLabel":
            continue
        off = list(p.get("off") or _actor_off(a))
        t0, t1 = _life(a)
        tm = 0.5 * (t0 + t1)
        for fp in placed:
            fa = fp.get("actor")
            if not _is_flag_cutout(fa):
                continue
            ba = _box_at(fa, ep, fp.get("off") or _actor_off(fa), tm)
            bb = _box_at(a, ep, off, tm)
            if not (ba and bb and _intersects(ba, bb)):
                continue
            for dx, dy in ((0, -72), (80, -48), (-80, -48), (0, -120), (120, 0), (-120, 0)):
                trial = [off[0] + dx, off[1] + dy]
                bb2 = _box_at(a, ep, trial, tm)
                if bb2 and ba and not _intersects(ba, bb2):
                    off = trial
                    break
        a.off = off
        p["off"] = off

    for a in ep.actors:
        if not hasattr(a, "layout_id"):
            a.layout_id = ep.actors.index(a)
        t0, t1 = _life(a)
        a.t0, a.t1 = t0, t1
        if _is_flag_cutout(a) and t1 - t0 < 1.0:
            a.t1 = max(t1, t0 + 1.0)
    _sync_layout_entries(layout, actors, ep)
    if layout_path and key:
        os.makedirs(os.path.dirname(layout_path), exist_ok=True)
        json.dump(layout, open(layout_path, "w"), indent=1)
    return layout
