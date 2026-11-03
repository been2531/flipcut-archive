"""fc_capgate — preflight gates from t701u/t702u (중현 님: "그래픽이 자막을 가려버리면 안되고", "크게 나온 배와 작게 나온 배가 같이 있는
장면은 더욱 더 아마추어같아 / 현실성있게 다가가야지").

[caption-occlusion]  Nothing drawn over the map may sit under a caption.
  * burned-in caption box per cue = the exact ggt_caption text box (Roboto CAP size/weight, centre CAP yc*H) padded 22 px x / 16 px y,
    checked every 0.1 s while the cue is on screen: ANY actor pixels (pills, BigNums, labels + leader arrows, flags, photos, glows,
    fills, routes, ships and wakes; only the sea plate actors are exempt) with alpha > 0.20 covering > 0.5 % of the box -> FAIL.
  * YouTube Shorts caption zone (where the Shorts player draws CC and where our burned captions sit): SHORTS_CC = x 90..990,
    y 1220..1500 on 1080x1920, checked at EVERY sample whether or not a cue is on: overlay graphics (everything except sea plates,
    ships and wakes) covering > 0.2 % of the zone -> FAIL.
[mixed-scale-ships]  Every ship visible in a frame must be drawn at the ground scale the camera altitude implies:
  ship px-per-metre = on-screen hull length / real hull length; ground px-per-metre = view scale / (R cos lat).
  FAIL when two visible ships differ by > 15 % or any visible ship differs from the ground scale by > 15 % (sampled every 0.2 s).
  Ships are taken from actors' ships_on_screen(view, t) (HeroShipFX, TrueFleetFX - fc_truefleet) and from PayoffRoutesFX riders whose
  file is a ship sprite (fixed px riders -> they fail unless they happen to be true scale)."""
import math, re, numpy as np, skia

SEA_TYPES = ("SeaSurfaceFX", "PhotoSeaIceFX", "DaylightClarityFX")   # sea plates + full-frame grades are the picture, not overlays
SHIP_TYPES = ("HeroShipFX", "TrueFleetFX", "ShipVoyageFX")
SHORTS_CC = (90, 1220, 990, 1500)
SHIP_RE = re.compile(r"ship|tanker|container|carrier|boat|vessel|freighter|lng", re.I)

def caption_box(txt):
    import ggt_kit as K, gt
    W, H = gt.W, gt.H; C = K.CAP; it = txt.startswith("*"); txt = txt.lstrip("*")
    f = skia.Font(K._tf("Roboto", C["wt"], it), C["size"]); w = f.measureText(txt); y = H * C["yc"] + C["size"] * 0.36
    return (int(W / 2 - w / 2 - 22), int(y - C["size"] * 0.80 - 16), int(W / 2 + w / 2 + 22), int(y + C["size"] * 0.28 + 16))

def _alpha(acts, view, t, W, H):
    sf = skia.Surface(W, H); c = sf.getCanvas(); c.clear(skia.Color4f(0, 0, 0, 0))
    for a in sorted(acts, key=lambda a: getattr(a, "z", 0)):
        try: a.draw(c, view, t)
        except Exception: pass
    return sf.makeImageSnapshot().toarray()[..., 3].astype(np.float32) / 255.0

def _is(a, names): return any(c.__name__ in names for c in type(a).__mro__)
def _on(a, t):
    try: return bool(a.env(t))
    except Exception: return getattr(a, "t0", 0) - 0.3 <= t <= getattr(a, "t1", 1e9) + 0.6
def _name(a): return type(a).__name__ + "#" + str(getattr(a, "tag", "") or getattr(a, "txt", "") or "")[:28]

def caption_occlusion(ep, TOT, caps, step=0.2, box_frac=0.005, zone_frac=0.002, a_min=0.20):
    import gt
    W, H = gt.W, gt.H; fails = []; rows = []
    acts = [a for a in ep.actors if not _is(a, SEA_TYPES)]
    gfx = [a for a in acts if not _is(a, SHIP_TYPES)]
    zx0, zy0, zx1, zy1 = SHORTS_CC
    ts = sorted(set([round(x, 2) for x in np.arange(0.0, TOT, step)] + [round(c["start"] + 0.05, 2) for c in caps] + [round(c["end"] - 0.02, 2) for c in caps]))
    for t in ts:
        view = ep.cam(t)[1]
        if not (isinstance(view, tuple) and len(view) >= 3): continue
        live = [a for a in acts if _on(a, t)]
        if not live: continue
        cue = next((c for c in caps if c["start"] - 0.02 <= t < c["end"] + 0.06), None)
        al_all = None
        if cue:
            x0, y0, x1, y1 = caption_box(cue["text"]); al_all = _alpha(live, view, t, W, H)
            reg = al_all[max(0, y0):y1, max(0, x0):x1]; fr = float((reg > a_min).mean()) if reg.size else 0.0
            if fr > box_frac:
                who = [_name(a) for a in live if float((_alpha([a], view, t, W, H)[max(0, y0):y1, max(0, x0):x1] > a_min).mean()) > box_frac * 0.5]
                rows.append(dict(t=t, kind="caption", text=cue["text"], frac=round(fr, 4), who=who))
        lg = [a for a in live if a in gfx]
        if lg:
            alz = _alpha(lg, view, t, W, H)[zy0:zy1, zx0:zx1]; fz = float((alz > a_min).mean())
            if fz > zone_frac:
                who = [_name(a) for a in lg if float((_alpha([a], view, t, W, H)[zy0:zy1, zx0:zx1] > a_min).mean()) > zone_frac * 0.5]
                rows.append(dict(t=t, kind="shorts_zone", frac=round(fz, 4), who=who))
    # group consecutive samples per (kind, who)
    grp = {}
    for r in rows:
        k = r["kind"]; L = grp.setdefault(k, [])
        if L and r["t"] - L[-1][-1]["t"] <= step * 1.6: L[-1].append(r)
        else: L.append([r])
    runs = [(k, rs) for k, L in grp.items() for rs in L]
    for kind, rs in runs:
        who = sorted(set(w for x in rs for w in x["who"]))
        fails.append(f"[caption-occlusion] {kind} covered {rs[0]['t']:.1f}-{rs[-1]['t']:.1f}s (max {max(x['frac'] for x in rs) * 100:.1f}% of the "
                     f"{'caption box' if kind == 'caption' else 'Shorts caption zone'}) by {list(who) or ['(combined)']}"
                     + (f" over '{rs[0].get('text')}'" if kind == "caption" else ""))
    return rows, fails

def _rider_ships(a, view, t):
    import fc_actors as FA
    out = []
    if not _on(a, t): return out
    dt = t - a.t0
    for r in getattr(a, "riders", []):
        if not SHIP_RE.search(str(r.get("file", ""))): continue
        if dt < r.get("delay", 0.0) and not r.get("loop"): continue
        u = ((dt - r.get("delay", 0.0)) / r.get("dur", 2.0)) % 1.0 if r.get("loop") else min(1.0, max(0.0, (dt - r.get("delay", 0.0)) / r.get("dur", 2.0)))
        pm = skia.PathMeasure(FA.screen_path(view, r["spline"]), False); L = pm.getLength(); pt = pm.getPosTan(float(L * u))
        if pt: out.append((float(pt[0].x()), float(pt[0].y()), float(r["px"]), None, r["file"]))
    return out

def mixed_scale(ep, TOT, step=0.2, tol=None, min_px=2.0):
    """[mixed-scale-ships] (t702u, reworked t703u readable-scale policy - fc_shipscale):
      * consistent: every visible ship (weight >= 0.5) in a frame shares ONE px-per-metre within +-frame_tol (no big+small mix), and
        that scale equals the policy scale for the camera (true x fc_shipscale.factor(view)) within +-frame_tol (mode "true": ground);
      * readable: a key ship (actor.key / hero) fully inside the frame and >= 0.5 visible must be drawn >= read_min_px - no specks."""
    import gt, fc_truefleet as TF, fc_shipscale as SS
    W, H = gt.W, gt.H; rows = []; fails = []; pol = SS.POLICY; tol = pol["frame_tol"] if tol is None else tol
    for t in np.arange(0.0, TOT, step):
        t = float(round(t, 2)); view = ep.cam(t)[1]
        if not (isinstance(view, tuple) and len(view) >= 3): continue
        lat_c = math.degrees(2 * math.atan(math.exp(view[1])) - math.pi / 2); g = TF.px_per_m(view, lat_c) * SS.factor(view)
        ships = []; specks = []
        for a in ep.actors:
            if hasattr(a, "ships_on_screen"): got = a.ships_on_screen(view, t)
            elif hasattr(a, "riders"): got = _rider_ships(a, view, t)
            else: continue
            for it in got:
                x, y, px, Lm, f = it[:5]; w = it[5] if len(it) > 5 else 1.0
                if w < 0.5 or px < min_px or not (0 <= x <= W and 0 <= y <= H): continue
                Lm = Lm or TF.ship_len(f); mf = getattr(a, "max_factor", None)
                ships.append((_name(a), px / Lm / (min(1.0, mf / SS.factor(view)) if mf else 1.0)))   # structure-fitted fleets: expected = capped factor
                key = getattr(a, "key", False) or _is(a, ("HeroShipFX",))
                if key and px < pol["read_min_px"] and px * 0.5 < x < W - px * 0.5 and px * 0.5 < y < H - px * 0.5: specks.append((_name(a), round(px, 1)))
        if specks: rows.append(dict(t=t, kind="speck", worst=min(p for _, p in specks), n=len(specks), ships=sorted(set(n for n, _ in specks))))
        if not ships: continue
        vals = [v for _, v in ships]; worst = max(max(vals) / min(vals), max(max(v / g, g / v) for v in vals))
        if worst > 1 + tol: rows.append(dict(t=t, kind="mix", worst=round(worst, 2), n=len(ships), ships=sorted(set(n for n, _ in ships)), policy_ppm=round(g, 4)))
    grp = {}
    for r in rows: grp.setdefault((r["kind"], tuple(r["ships"])), []).append(r)
    for (kind, who), rs in grp.items():
        if kind == "mix":
            fails.append(f"[mixed-scale-ships] {rs[0]['t']:.1f}-{rs[-1]['t']:.1f}s ships off the frame's one ship scale (policy {pol['mode']}) / each other by up to x{max(r['worst'] for r in rs):.2f} (> {1 + tol:.2f}): {list(who)} - use fc_truefleet / fc_shipscale")
        else:
            fails.append(f"[mixed-scale-ships] {rs[0]['t']:.1f}-{rs[-1]['t']:.1f}s key ship drawn as a speck ({min(r['worst'] for r in rs)} px < read_min_px {pol['read_min_px']}): {list(who)} - readable-scale policy (t703u)")
    return rows, fails

# ---------------------------------------------------------------- [duplicate-marker] (t703u 중현 님: "X 표시도 겹쳐서 2번 할 이유가 잘 안보인다")
MARKER_FUNCS = [("ggt_cinema_skills", "draw_red_x_stamp", "x_stamp"), ("ggt_cinema_skills", "draw_sniper_reticle", "reticle"),
                ("cinema_fx", "draw_pushpin", "pushpin"), ("cinema_fx", "draw_stamp", "stamp"), ("ggt_sprites", "draw_ggt_pin", "pin")]
def duplicate_markers(ep, TOT, step=0.1, near=1.0, min_r=24.0):
    """Every identical marker (X stamp, reticle, pushpin, text stamp, map pin) drawn in a frame is recorded; two of the same kind whose
    centres are closer than the larger radius (min 24 px) in the same frame = the SAME mark stacked twice -> FAIL (keep one, best-timed).
    Several distinct, non-overlapping marks (e.g. a row of X stamps) are intended and never flagged (t703u 07:02 clarification)."""
    import importlib, gt
    W, H = gt.W, gt.H; rec = []; orig = []
    def wrap(mod, fn, kind):
        f0 = getattr(mod, fn)
        def w(cv, x, y, *a, **k):
            r = float(k.get("r", k.get("scale", 1.0) * 40.0 if kind in ("pushpin", "pin") else (a[0] if a and isinstance(a[0], (int, float)) else 42.0)))
            if kind == "stamp": r = 0.5 * float(k.get("w", 240))
            al = float(k.get("al", 1.0)); rec.append((kind, float(x), float(y), abs(r), al)); return f0(cv, x, y, *a, **k)
        return f0, w
    mods = []
    for mn, fn, kind in MARKER_FUNCS:
        try: m = importlib.import_module(mn)
        except Exception: continue
        if not hasattr(m, fn): continue
        f0, w = wrap(m, fn, kind); setattr(m, fn, w); orig.append((m, fn, f0))
        for other in ("fc_actors", "ggt_cinema_skills", "ggt_fx", "props", "cinema_fx"):   # modules that did `from x import fn`
            try: om = importlib.import_module(other)
            except Exception: continue
            if getattr(om, fn, None) is f0: setattr(om, fn, w); orig.append((om, fn, f0))
    rows = []
    try:
        sf = skia.Surface(W, H); c = sf.getCanvas()
        for t in np.arange(0.0, TOT, step):
            t = float(round(t, 2)); view = ep.cam(t)[1]
            if not (isinstance(view, tuple) and len(view) >= 3): continue
            rec.clear()
            for a in ep.actors:
                if not _on(a, t): continue
                try: a.draw(c, view, t)
                except Exception: pass
            ms = [m for m in rec if m[4] > 0.15 and m[3] > 2]
            for i in range(len(ms)):
                for j in range(i + 1, len(ms)):
                    a_, b_ = ms[i], ms[j]
                    if a_[0] != b_[0]: continue
                    if math.hypot(a_[1] - b_[1], a_[2] - b_[2]) < near * max(min_r, a_[3], b_[3]):
                        rows.append(dict(t=t, kind=a_[0], at=(round(a_[1]), round(a_[2])), at2=(round(b_[1]), round(b_[2]))))
    finally:
        for m, fn, f0 in orig: setattr(m, fn, f0)
    fails = []; grp = {}
    for r in rows: grp.setdefault(r["kind"], []).append(r)
    for k, rs in grp.items():
        fails.append(f"[duplicate-marker] {rs[0]['t']:.1f}-{rs[-1]['t']:.1f}s two '{k}' markers drawn on top of each other (e.g. {rs[0]['at']} / {rs[0]['at2']}) - keep one, best-timed (t703u)")
    return rows, fails

# ---------------------------------------------------------------- [ship-label-overlap] (t703u review: an enlarged ship's wake touched the
# 'ZERO PUMPS' pill) - ships AND their wake trails must never run under/over a text graphic: pills (actor.label dicts), CountryLabels, BigNums
TEXT_TYPES = ("CountryLabel", "BigNum")
def _pill_box(lb):
    if not isinstance(lb, dict) or "text" not in lb: return None
    sz = float(lb.get("size", 48)); w = len(str(lb["text"])) * sz * 0.62 + 2 * float(lb.get("pad_x", 24)); h = sz * 1.15 + 2 * float(lb.get("pad_y", 10))
    x, y = float(lb.get("x", 540)), float(lb.get("y", 300)); return (int(x - w / 2), int(y - h / 2), int(x + w / 2), int(y + h / 2))
def ship_label_overlap(ep, TOT, step=0.2, a_min=0.20, max_px=150):
    import gt
    W, H = gt.W, gt.H; rows = []
    ships = [a for a in ep.actors if _is(a, SHIP_TYPES)]
    texts = [a for a in ep.actors if _is(a, TEXT_TYPES)]
    pills = [a for a in ep.actors if _pill_box(getattr(a, "label", None) or (getattr(a, "kw", {}) or {}).get("label")) is not None]
    for t in np.arange(0.0, TOT, step):
        t = float(round(t, 2)); view = ep.cam(t)[1]
        if not (isinstance(view, tuple) and len(view) >= 3): continue
        ls = [a for a in ships if _on(a, t)]
        if not ls: continue
        lt = [a for a in texts if _on(a, t)]; lp = [a for a in pills if _on(a, t)]
        if not lt and not lp: continue
        sm = _alpha(ls, view, t, W, H) > a_min
        tm = _alpha(lt, view, t, W, H) > 0.5 if lt else np.zeros((H, W), bool)   # text counts once it is readable (>= 0.5 alpha; skips the fading slam-in frame)
        for a in lp:
            lb = getattr(a, "label", None); b = _pill_box(lb)
            d = lb.get("delay", 0.0); u = lb.get("until")
            dt = t - a.t0
            if dt < d or (u is not None and dt > u + 0.3): continue
            tm[max(0, b[1]):b[3], max(0, b[0]):b[2]] = True
        n = int((sm & tm).sum())
        if n > max_px: rows.append(dict(t=t, px=n, ships=[_name(a) for a in ls]))
    fails = []
    if rows:
        fails.append(f"[ship-label-overlap] {rows[0]['t']:.1f}-{rows[-1]['t']:.1f}s ship hull/wake overlaps a pill/label/number (max {max(r['px'] for r in rows)} px) by {sorted(set(s for r in rows for s in r['ships']))} - move/retime the ship or trim its wake")
    return rows, fails

# ---------------------------------------------------------------- [text-occlusion] (t721u 중현 님: "그리고 글자 좀 가리지마 그래픽이든 뭐든")
# EVERY rendered text element (burned captions, CountryLabels, BigNums, Pills/Badges text, actor pill labels) vs EVERY graphic layer
# (glows, fills, splines, routes, X stamps, icons/props, flags, photos, ships, wakes, leader arrows of OTHER labels), sampled at EVERY
# frame (1/30 s) at half resolution.  Text mask = text pixels with alpha >= 0.5 (leader arrows excluded: they point AT things by design;
# an actor's pill text = its render with the label minus its render without it).  Graphic mask = alpha >= 0.15.  Overlap > px_min
# half-res pixels (~4x full-res) in any frame -> FAIL.  Only the map plate, sea-surface plates and full-frame grades are exempt.
TEXT_KIND_TYPES = ("CountryLabel", "BigNum", "Pill", "Label", "SerifText", "YearText", "BigTag", "GStamp", "Tag", "Counter", "Stamp")
def _alpha_s(acts, view, t, sc, Ws, Hs):
    sf = skia.Surface(Ws, Hs); c = sf.getCanvas(); c.clear(skia.Color4f(0, 0, 0, 0)); c.scale(sc, sc)
    for a in sorted(acts, key=lambda a: getattr(a, "z", 0)):
        try: a.draw(c, view, t)
        except Exception: pass
    return sf.makeImageSnapshot().toarray()[..., 3].astype(np.float32) / 255.0
RAW_A = 0.35; RAW_FRAC = 0.04
def text_occlusion(ep, TOT, caps=None, fps=30.0, sc=0.5, a_text=0.5, a_gfx=0.15, px_min=12):
    """every frame, on the SAME composite the renderer uses (fc_keepout): text alpha vs graphics alpha after the keep-out knock-out.
    With keep-out on this is the safety net (catches screen-layer / bypassing actors); with it off it measures raw occlusion."""
    import gt, fc_keepout as KO
    W, H = gt.W, gt.H; rows = []
    acts = [a for a in ep.actors if getattr(a, "layer", "map") == "map"]
    n = int(TOT * fps)
    for i in range(n + 1):
        t = round(i / fps, 4); view = ep.cam(t)[1]
        if not (isinstance(view, tuple) and len(view) >= 3): continue
        live = [a for a in acts if _on(a, t)]
        if not live: continue
        ta, ga = KO.keepout_alpha(ep, live, view, t, W, H, sc)
        tm = ta >= a_text
        if not tm.any(): continue
        k = int((tm & (ga >= a_gfx)).sum())
        # (t721u review) placement: the knock-out only hides; text must also be AUTHORED clear of glows / outlines / fills / ships.
        # raw (pre-knock-out) graphics under the text's dilated glyph zone > RAW_FRAC of it -> FAIL as well
        en = KO.ENABLED[0]; KO.ENABLED[0] = False
        try: _, graw = KO.keepout_alpha(ep, live, view, t, W, H, sc)
        finally: KO.ENABLED[0] = en
        rf = float((tm & (graw >= RAW_A)).sum()) / max(1, int(tm.sum()))
        if rf > RAW_FRAC: k = max(k, px_min + 1); rf_ = rf
        else: rf_ = None
        if k > px_min:
            who = []
            for a in live:
                if KO.kind(a) != "gfx": continue
                _, g1 = KO.keepout_alpha(ep, [a] + [b for b in live if KO.kind(b) == "text"], view, t, W, H, sc)
                kk = int((tm & (g1 >= a_gfx)).sum())
                if kk > px_min: who.append((_name(a), kk))
                elif rf_ is not None:
                    en = KO.ENABLED[0]; KO.ENABLED[0] = False
                    try: _, g2 = KO.keepout_alpha(ep, [a] + [b for b in live if KO.kind(b) == "text"], view, t, W, H, sc)
                    finally: KO.ENABLED[0] = en
                    f2 = float((tm & (g2 >= RAW_A)).sum()) / max(1, int(tm.sum()))
                    if f2 > RAW_FRAC / 2: who.append((_name(a) + f" under text {f2:.0%}", int(f2 * 100)))
            rows.append(dict(t=t, px=k, raw_frac=rf_, hits=who or [("(combined)", k)]))
    runs = []
    for r in rows:
        if runs and r["t"] - runs[-1][-1]["t"] <= 1.5 / fps: runs[-1].append(r)
        else: runs.append([r])
    fails = [f"[text-occlusion] {rs[0]['t']:.2f}-{rs[-1]['t']:.2f}s graphics cover text: {sorted(set(h[0] for x in rs for h in x['hits']))} (max {max(x['px'] for x in rs)} half-res px, raw {max((x.get('raw_frac') or 0) for x in rs) * 100:.0f}%)" for rs in runs]
    return rows, fails


def classify_text_occlusion_lean(rows, fps, min_dur=0.3, min_frac=0.05):
    """lean2d: FAIL when raw coverage >= min_frac for >= min_dur; shorter/smaller -> warn."""
    runs = []
    for r in rows:
        if runs and r["t"] - runs[-1][-1]["t"] <= 1.5 / fps:
            runs[-1].append(r)
        else:
            runs.append([r])
    hard, warn = [], []
    for rs in runs:
        dur = rs[-1]["t"] - rs[0]["t"]
        rf = max((x.get("raw_frac") or 0) for x in rs)
        msg = f"[text-occlusion] {rs[0]['t']:.2f}-{rs[-1]['t']:.2f}s graphics cover text: {sorted(set(h[0] for x in rs for h in x['hits']))} (max {max(x['px'] for x in rs)} half-res px, raw {rf * 100:.0f}%)"
        if dur + 1e-6 >= min_dur and rf >= min_frac:
            hard.append(msg)
        else:
            warn.append(msg)
    return hard, warn


def split_occlusion_runs(fails, min_dur=0.3):
    """Split occlusion fail messages into hard vs warn-by-duration (lean2d)."""
    hard, warn = [], []
    for m in fails:
        mo = re.search(r"([\d.]+)-([\d.]+)s", m)
        dur = float(mo.group(2)) - float(mo.group(1)) if mo else 999.0
        (warn if dur < min_dur else hard).append(m)
    return hard, warn
