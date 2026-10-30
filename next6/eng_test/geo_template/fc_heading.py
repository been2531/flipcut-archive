"""fc_heading — [heading-consistency] (t721u, 중현 님: ships in one scene share the same size AND the same direction; the $4M BID hero sat
diagonal to an anchorage queue). Every ship on screen in a frame (HeroShipFX / ShipVoyageFX hulls, TrueFleetFX fleets/queues/traffic)
must point within TOL deg of the frame's circular-mean heading. A ship that really turns or manoeuvres is exempt only when the spec
marks it: actor kw maneuver=True (whole actor) or ship dict "maneuver": True (one hull of a fleet).
Pre-render and analytic (route tangents / fleet state, no pixels)."""
import math, numpy as np
TOL = 15.0
def _on_frame(x, y, W=1080, H=1920, m=0): return -m <= x <= W + m and -m <= y <= H + m
def headings(ep, view, t, W=1080, H=1920):
    """[(name, x, y, deg_screen(y-down), maneuver)] for every visible hull."""
    import skia, fc_actors as FA
    out = []
    for a in ep.actors:
        mro = [c.__name__ for c in type(a).__mro__]
        try: al = float(a.env(t))
        except Exception: continue
        if al < 0.3: continue
        man = bool(getattr(a, "maneuver", False) or (getattr(a, "kw", {}) or {}).get("maneuver"))
        nm = type(a).__name__ + "#" + str(getattr(a, "tag", ""))
        if "TrueFleetFX" in mro:
            for sh, st, L, w in a._layout(view, t):
                if w * al < 0.3 or not _on_frame(st[0], st[1], W, H): continue
                out.append((nm, st[0], st[1], st[3] % 360.0, man or bool(sh.get("maneuver"))))
        elif "ShipVoyageFX" in mro and getattr(a, "path", None) is not None:
            try:
                pa = FA.screen_path(view, a.path); pm = skia.PathMeasure(pa, False); Lp = pm.getLength()
                if Lp <= 10: continue
                pt = pm.getPosTan(float(Lp * a.prog(t - a.t0)))
                if not pt: continue
                x, y = float(pt[0].x()), float(pt[0].y())
                if _on_frame(x, y, W, H): out.append((nm, x, y, math.degrees(math.atan2(pt[1].y(), pt[1].x())) % 360.0, man))
            except Exception: pass
    return out
def spread(hs):
    """(mean_deg, [(name, dev_deg)]) over non-manoeuvre hulls."""
    hs = [h for h in hs if not h[4]]
    if len(hs) < 2: return None, []
    r = np.radians([h[3] for h in hs]); m = math.degrees(math.atan2(np.sin(r).mean(), np.cos(r).mean())) % 360.0
    return m, [(h[0], abs((h[3] - m + 180.0) % 360.0 - 180.0)) for h in hs]
def audit(ep, TOT, step=0.2, tol=TOL):
    rows = []
    for t in np.arange(0.0, TOT, step):
        t = float(round(t, 2)); v = ep.cam(t)[1]
        if not (isinstance(v, tuple) and len(v) >= 3): continue
        m, dv = spread(headings(ep, v, t))
        bad = [(n, d) for n, d in dv if d > tol]
        if bad: rows.append(dict(t=t, mean=round(m, 1), bad=sorted(set(n for n, _ in bad)), max_dev=round(max(d for _, d in bad), 1)))
    runs = []
    for r in rows:
        if runs and r["t"] - runs[-1][-1]["t"] <= step * 1.5: runs[-1].append(r)
        else: runs.append([r])
    fails = [f"[heading-consistency] {rs[0]['t']:.1f}-{rs[-1]['t']:.1f}s ships point different ways (max {max(x['max_dev'] for x in rs)} deg off the frame mean {rs[0]['mean']}): {sorted(set(n for x in rs for n in x['bad']))} - align headings or mark a real manoeuvre (maneuver=True)"
             for rs in runs if len(rs) >= 3]   # >= 0.4 s (one-sample passes during a camera move are ignored, same as zoom-fit)
    return rows, fails
