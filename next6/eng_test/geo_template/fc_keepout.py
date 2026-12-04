"""fc_keepout — TEXT KEEP-OUT at authoring/render time (t721u 중현 님: "그리고 글자 좀 가리지마 그래픽이든 뭐든" /
"모번이나 말했던 것 같은데? 처음 제작할 때 부터 잘해야한다니까?").  Shared default for every map frame (gt.Episode._img and
ggt_kit._flat call draw_map_actors):
  1. base actors (sea-surface plates, full-frame grades) draw first - they are the picture, not overlays;
  2. every GRAPHIC actor (glows, fills, splines, routes, X stamps, icons/props, flags, photos, ships, wakes, rings) draws into ONE
     offscreen layer with its own pill label stripped;
  3. every TEXT element active this frame reserves a keep-out zone the moment it is drawn: CountryLabel / BigNum / Pill / Stamp text
     (leader arrows excluded - they point AT things), every actor pill label (exact pixels via fc_actors.draw_label) and the burned-in
     caption box of the current cue; the zone = text alpha dilated by PAD px and feathered by FEATHER px;
  4. the graphics layer is knocked out (DstOut) under the keep-out zones, composited, then all text draws on top.
So no graphic can ever cover text in a render, with no manual re-positioning.  preflight [text-occlusion] remains the safety net and
checks the SAME composite (keepout_alpha) - it catches anything drawn outside this path (screen-layer actors, transitions)."""
import os
import skia, numpy as np
PAD = 10.0; FEATHER = 5.0; ENABLED = [True]
KO_SCALE = float(os.environ.get("FC_KO_SCALE", "0.375"))
_KO_CACHE = {}
_PROFILE_KO_S = 0.0
SEA_TYPES = ("SeaSurfaceFX", "PhotoSeaIceFX", "DaylightClarityFX")
TEXT_TYPES = ("CountryLabel", "BigNum", "Pill", "Label", "SerifText", "YearText", "BigTag", "GStamp", "Tag", "Counter", "Stamp")
def _is(a, names): return any(c.__name__ in names for c in type(a).__mro__)
def kind(a):
    if _is(a, SEA_TYPES): return "base"
    if _is(a, TEXT_TYPES): return "text"
    return "gfx"
def _pilled(a): return isinstance(getattr(a, "label", None), dict) and a.label.get("text") and getattr(a, "f_lab", None) is not None
def _skip_pill_in_mask(a):
    """Spline FX clip their own glow around pill text; keep-out must not punch a dark plate through the halo."""
    if hasattr(a, "spline"):
        return True
    return type(a).__name__ in ("GlowSplineFX", "ClipGlowSplineFX")
def _draw_pill(a, cv, t):
    import fc_actors as FA
    try:
        al = a.env(t)
        if not al: return
        dt = t - a.t0; FA.draw_label(cv, a.label, dt, a.bobv(dt), al, a.f_lab)
    except Exception: pass
def _draw_nolabel(a, cv, view, t, draw):
    if _pilled(a):
        lb = a.label; a.label = None
        try: draw(a, cv, view, t)
        finally: a.label = lb
    else: draw(a, cv, view, t)
def _caption_rect(ep, t):
    try:
        import fc_capgate as CG
        for c in (getattr(ep, "caps", None) or []):
            if isinstance(c, dict) and c.get("start", 1e9) - 0.02 <= t < c.get("end", -1) + 0.06: return CG.caption_box(c["text"])
    except Exception: pass
    return None
def _actor_live(a, t):
    try:
        return float(a.t0) <= t <= float(a.t1)
    except Exception:
        return False
def keepout_image(ep, acts, view, t, draw, W, H, sc=1.0):
    """skia image whose alpha = the keep-out zones (text pixels, no leaders) BEFORE dilation."""
    sf = skia.Surface(int(W * sc), int(H * sc)); c = sf.getCanvas(); c.clear(skia.Color4f(0, 0, 0, 0)); c.scale(sc, sc)
    for a in acts:
        k = kind(a)
        if k == "text" and _actor_live(a, t):
            ld = getattr(a, "leader", None)
            if ld: a.leader = None
            try: draw(a, c, view, t)
            except Exception: pass
            finally:
                if ld: a.leader = ld
        elif k == "gfx" and _actor_live(a, t):
            if _pilled(a) and not _skip_pill_in_mask(a): _draw_pill(a, c, t)
            for lab in getattr(a, "extra_labels", None) or []:
                if lab.get("text"):
                    import fc_actors as FA
                    f = lab.get("_font") or (getattr(a, "f_lab", None) if lab is getattr(a, "label", None) else None)
                    if f is None:
                        import ggt_sprites as GS
                        f = GS._font("Fredoka", 700, lab.get("size", 38))
                    try:
                        dt = t - a.t0
                        FA.draw_label(c, lab, dt, a.bobv(dt) if hasattr(a, "bobv") else 0.0, a.env(t) if hasattr(a, "env") else 1.0, f)
                    except Exception:
                        pass
    r = _caption_rect(ep, t)
    if r: c.drawRect(skia.Rect(*r), skia.Paint(Color=skia.ColorWHITE))
    return sf.makeImageSnapshot()
def _ko_paint(sc=1.0):
    d = PAD * sc; f = FEATHER * sc
    # alpha x3: once text is >= 1/3 visible its zone is fully reserved (semi-transparent / fading text still gets a clean hole)
    boost = skia.ImageFilters.ColorFilter(skia.ColorFilters.Matrix([0,0,0,0,1, 0,0,0,0,1, 0,0,0,0,1, 0,0,0,3,0]), skia.ImageFilters.Dilate(d + f / 2.0, d + f / 2.0))
    flt = skia.ImageFilters.Blur(f / 2.0, f / 2.0, skia.TileMode.kDecal, boost)
    return skia.Paint(ImageFilter=flt, BlendMode=skia.BlendMode.kDstOut)
def _mask_bounds(ko_img, W, H, sc):
    """Full-frame bounds (px) that need DstOut, from low-res keep-out alpha."""
    try:
        a = ko_img.toarray()[..., 3]
    except Exception:
        return (0, 0, W, H)
    if a.max() < 4:
        return None
    ys, xs = np.where(a > 8)
    if len(xs) == 0:
        return None
    pad = int((PAD + FEATHER * 2) / max(sc, 1e-3)) + 4
    x0 = max(0, int(xs.min() / sc) - pad)
    y0 = max(0, int(ys.min() / sc) - pad)
    x1 = min(W, int(xs.max() / sc) + pad + 1)
    y1 = min(H, int(ys.max() / sc) + pad + 1)
    if x1 <= x0 or y1 <= y0:
        return None
    return (x0, y0, x1, y1)
def _ko_cache_key(ep, t, view):
    v = view if isinstance(view, (tuple, list)) and len(view) >= 3 else (0, 0, 1)
    return (id(ep), int(t * 20), round(float(v[0]), 4), round(float(v[2]), 5))
def draw_map_actors(ep, cv, view, t, actors, draw, W, H):
    """draw(a, cv, view, t) draws one actor (plain a.draw or ggt_kit.draw_actor with roll)."""
    global _PROFILE_KO_S
    import time as _time
    _t0 = _time.time()
    acts = sorted(actors, key=lambda a: getattr(a, "z", 0))
    if not ENABLED[0]:
        for a in acts: draw(a, cv, view, t)
        _PROFILE_KO_S += _time.time() - _t0
        return
    for a in acts:
        if kind(a) == "base": draw(a, cv, view, t)
    gfx = [a for a in acts if kind(a) == "gfx" and _actor_live(a, t)]
    txt = [a for a in acts if kind(a) == "text" and _actor_live(a, t)]
    cap_r = _caption_rect(ep, t)
    if not txt and cap_r is None:
        for a in gfx: _draw_nolabel(a, cv, view, t, draw)
        for a in txt: draw(a, cv, view, t)
        for a in gfx:
            if _pilled(a): _draw_pill(a, cv, t)
        _PROFILE_KO_S += _time.time() - _t0
        return
    sc = KO_SCALE
    ck = _ko_cache_key(ep, t, view)
    ko = _KO_CACHE.get(ck)
    if ko is None:
        ko = keepout_image(ep, acts, view, t, draw, W, H, sc=sc)
        _KO_CACHE[ck] = ko
        if len(_KO_CACHE) > 800:
            _KO_CACHE.clear()
    bounds = _mask_bounds(ko, W, H, sc)
    cv.saveLayer(None, None)
    for a in gfx: _draw_nolabel(a, cv, view, t, draw)
    if bounds is not None:
        x0, y0, x1, y1 = bounds
        cv.save()
        cv.clipRect(skia.Rect(x0, y0, x1, y1), skia.ClipOp.kIntersect, True)
        src = skia.Rect(0, 0, ko.width(), ko.height())
        dst = skia.Rect(0, 0, W, H)
        cv.drawImageRect(ko, src, dst, skia.SamplingOptions(skia.FilterMode.kLinear), _ko_paint(sc))
        cv.restore()
    cv.restore()
    for a in txt: draw(a, cv, view, t)
    for a in gfx:
        if _pilled(a): _draw_pill(a, cv, t)
        for lab in getattr(a, "extra_labels", None) or []:
            if lab is getattr(a, "label", None) or not lab.get("text"):
                continue
            import ggt_sprites as GS
            f = lab.get("_font") or GS._font("Fredoka", 700, lab.get("size", 38))
            try:
                dt = t - a.t0
                import fc_actors as FA
                FA.draw_label(cv, lab, dt, a.bobv(dt), a.env(t), f)
            except Exception:
                pass
    _PROFILE_KO_S += _time.time() - _t0
def keepout_alpha(ep, actors, view, t, W, H, sc=0.5):
    """(gate) (text_alpha, graphics_alpha_after_knockout) at scale sc, from the same composite rules as the render."""
    acts = sorted(actors, key=lambda a: getattr(a, "z", 0)); draw = lambda a, c, v, tt: a.draw(c, v, tt)
    Ws, Hs = int(W * sc), int(H * sc)
    txt = keepout_image(ep, acts, view, t, draw, W, H, sc)
    sf = skia.Surface(Ws, Hs); c = sf.getCanvas(); c.clear(skia.Color4f(0, 0, 0, 0)); c.save(); c.scale(sc, sc)
    for a in acts:
        if kind(a) == "gfx": _draw_nolabel(a, c, view, t, draw)
    c.restore()
    if ENABLED[0]: c.drawImage(txt, 0, 0, skia.SamplingOptions(), _ko_paint(sc))
    ga = sf.makeImageSnapshot().toarray()[..., 3].astype(np.float32) / 255.0
    ta = txt.toarray()[..., 3].astype(np.float32) / 255.0
    return ta, ga
