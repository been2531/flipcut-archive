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

def mixed_scale(ep, TOT, step=0.2, tol=0.15, min_px=2.0):
    import gt, fc_truefleet as TF
    W, H = gt.W, gt.H; rows = []; fails = []
    for t in np.arange(0.0, TOT, step):
        t = float(round(t, 2)); view = ep.cam(t)[1]
        if not (isinstance(view, tuple) and len(view) >= 3): continue
        lat_c = math.degrees(2 * math.atan(math.exp(view[1])) - math.pi / 2); g = TF.px_per_m(view, lat_c)
        ships = []
        for a in ep.actors:
            if hasattr(a, "ships_on_screen"): got = a.ships_on_screen(view, t)
            elif hasattr(a, "riders"): got = _rider_ships(a, view, t)
            else: continue
            for x, y, px, Lm, f in got:
                if px < min_px or not (0 <= x <= W and 0 <= y <= H): continue
                Lm = Lm or TF.ship_len(f); ships.append((_name(a), px / Lm))
        if not ships: continue
        vals = [v for _, v in ships]; worst = max(max(vals) / min(vals), max(max(v / g, g / v) for v in vals))
        if worst > 1 + tol: rows.append(dict(t=t, worst=round(worst, 2), n=len(ships), ships=sorted(set(n for n, _ in ships)), ground_ppm=round(g, 4)))
    grp = {}
    for r in rows: grp.setdefault(tuple(r["ships"]), []).append(r)
    for who, rs in grp.items():
        fails.append(f"[mixed-scale-ships] {rs[0]['t']:.1f}-{rs[-1]['t']:.1f}s ships off the camera's ground scale / each other by up to x{max(r['worst'] for r in rs):.2f} (> {1 + tol:.2f}): {list(who)} - draw ships at true scale (fc_truefleet)")
    return rows, fails
