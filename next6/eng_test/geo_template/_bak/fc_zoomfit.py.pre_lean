"""fc_zoomfit — CONTENT-DERIVED CAMERA ZOOM (t721u, 중현 님 09:25: "그래픽, 글자가 다 잘보이도록 카메라 줌인 줌아웃 레벨도 고려해야 하고").
Pre-render, analytic (quarter-res actor alpha on an oversized canvas, no video render):
  for every sample t, each ACTIVE overlay element (env >= 0.5; sea plates, grades, clouds and ships excluded - ships have fc_shipscale)
  is drawn at the camera view onto a 3W x 3H canvas so off-frame parts are measured, then
    text (CountryLabel/BigNum/...; leader arrow excluded): >= 99 % of its pixels inside the safe box (48 px margins, y <= 1060) and
        glyph box height >= TEXT_MIN_PX;
    compact graphic (whole extent fits the safe box at this zoom): >= 97 % of its pixels inside the frame;
    extended graphic (route/fill bigger than the frame at this zoom): >= 50 % visible, and visible extent >= GFX_MIN_PX.
  zoom_range(ep, t) scans the camera width at the same centre and returns the [km_min, km_max] band where every active element
  passes -> authors set camera segments inside it (CLI: python fc_zoomfit.py ep_ggt.py prints the band per camera segment);
  audit() is the preflight [zoom-fit] gate (fails on any >= 0.4 s run outside the band, with the suggested band)."""
import math, re, numpy as np, skia
SAFE = (max(48, round(0.05 * 1080)), round(0.065 * 1920), min(1032, round(0.95 * 1080)), 1060);   # (SAFE = qc_kit.SAFE Shorts UI box + 48 px rule + y<=1060)
TEXT_MIN_PX = 34; GFX_MIN_PX = 40; SC = 0.25
EXEMPT = re.compile(r"Sea|Clarity|Cloud|Fleet|Ship|Traffic|Grade|Vignette|Haze|Rain|Photo", re.I)
def _mro(a): return [c.__name__ for c in type(a).__mro__]
def _kind(a):
    import fc_keepout as KO
    if any(EXEMPT.search(n) for n in _mro(a)) or KO.kind(a) == "base": return None
    if getattr(a, "layer", "map") != "map": return None
    return "text" if KO.kind(a) == "text" else "gfx"
def _active(a, t):
    try: return float(a.env(t)) >= 0.5
    except Exception: return getattr(a, "t0", 0) + 0.3 <= t <= getattr(a, "t1", -1) - 0.3
def _alpha(a, view, t, W, H, sc=SC, keep_leader=False):
    w, h = int(3 * W * sc), int(3 * H * sc); sf = skia.Surface(w, h); c = sf.getCanvas(); c.clear(skia.Color4f(0, 0, 0, 0))
    c.translate(W * sc, H * sc); c.scale(sc, sc)
    ld = getattr(a, "leader", None) if (_kind(a) == "text" and not keep_leader) else None
    if ld: a.leader = None
    lb = getattr(a, "label", None) if isinstance(getattr(a, "label", None), dict) else None
    if lb: a.label = None   # screen-fixed pills are zoom-independent (checked by safe-area/box gates)
    try: a.draw(c, view, t)
    except Exception: pass
    finally:
        if ld: a.leader = ld
        if lb: a.label = lb
    return sf.makeImageSnapshot().toarray()[..., 3] > 38
def check(a, view, t, W, H, sc=SC):
    """-> None if OK else short reason."""
    m = _alpha(a, view, t, W, H, sc); n = int(m.sum())
    if n < 4: return None
    ys, xs = np.nonzero(m); ox, oy = W * sc, H * sc
    x0, x1, y0, y1 = (xs.min() - ox) / sc, (xs.max() - ox) / sc, (ys.min() - oy) / sc, (ys.max() - oy) / sc
    def inside(b): return int(m[int(oy + b[1] * sc):int(oy + b[3] * sc), int(ox + b[0] * sc):int(ox + b[2] * sc)].sum()) / n
    if _kind(a) == "text":
        f = inside(SAFE)
        if f < 0.99: return f"text off safe area ({f:.0%} inside, box {int(x0)},{int(y0)}-{int(x1)},{int(y1)})"
        if y1 - y0 < TEXT_MIN_PX: return f"text {y1 - y0:.0f}px tall < {TEXT_MIN_PX}"
        ld = getattr(a, "leader", None)
        if ld and ld.get("to") is not None:   # anchor rule (t721u review): a label appears only while the thing it points at is in frame
            try:
                import ggt_motion as GM
                tx, ty = GM._pos(ld["to"], view, t); o = ld.get("off", (0, 0)); tx += o[0]; ty += o[1]
                if not (0 <= tx <= W and 0 <= ty <= H): return f"anchor target off-frame ({tx:.0f},{ty:.0f}) - show the label once its subject is in frame"
            except Exception: pass
        if getattr(a, "leader", None):   # the leader arrow must land on screen: a label pointing at something off-frame reads as broken
            am = _alpha(a, view, t, W, H, sc, keep_leader=True) & ~m; na = int(am.sum())
            if na > 8:
                fa = int(am[int(oy):int(oy + H * sc), int(ox):int(ox + W * sc)].sum()) / na
                if fa < 0.97: return f"leader arrow points off-frame ({fa:.0%} of arrow visible)"
        return None
    ext = (x1 - x0) > (SAFE[2] - SAFE[0]) or (y1 - y0) > (SAFE[3] - SAFE[1])
    fr = inside((0, 0, W, H))
    if not ext and fr < 0.97: return f"graphic partly off-frame ({fr:.0%} visible)"
    if ext and fr < 0.5: return f"graphic mostly off-frame ({fr:.0%} visible)"
    vm = m[int(oy):int(oy + H * sc), int(ox):int(ox + W * sc)]
    if vm.any():
        vy, vx = np.nonzero(vm); dim = max(vx.max() - vx.min(), vy.max() - vy.min()) / sc
        if dim < GFX_MIN_PX: return f"graphic only {dim:.0f}px on screen (< {GFX_MIN_PX})"
    return None
def live(ep, t): return [a for a in ep.actors if _kind(a) and _active(a, t)]
def zoom_range(ep, t, W=1080, H=1920, span=1.6, n=17):
    """[km_min, km_max] around the camera width at t where every active element passes (None if none)."""
    v = ep.cam(t)[1]; acts = live(ep, t); ok = []
    fs = np.exp(np.linspace(-span, span, n))
    for f in fs:
        vv = (v[0], v[1], v[2] * f) + tuple(v[3:])
        ok.append(all(check(a, vv, t, W, H, 0.125) is None for a in acts))
    km = lambda f: 1080 * 6371.0 / (v[2] * f)
    good = [km(f) for f, o in zip(fs, ok) if o]
    return (round(min(good), 2), round(max(good), 2)) if good else None
def audit(ep, TOT, step=0.2, W=1080, H=1920):
    rows = []
    for t in np.arange(0.0, TOT, step):
        t = float(round(t, 2)); v = ep.cam(t)[1]
        if not (isinstance(v, tuple) and len(v) >= 3): continue
        for a in live(ep, t):
            r = check(a, v, t, W, H)
            if r: rows.append((t, type(a).__name__ + "#" + str(getattr(a, "tag", "") or getattr(a, "txt", ""))[:24], r))
    by = {}
    for t, nm, r in rows: by.setdefault(nm, []).append((t, r))
    fails = []
    for nm, L in by.items():
        runs = []; 
        for t, r in L:
            if runs and t - runs[-1][-1][0] <= step * 1.5: runs[-1].append((t, r))
            else: runs.append([(t, r)])
        for rs in runs:
            if len(rs) < 3: continue   # >= 0.4 s (entry/exit animations and one-frame passes are ignored)
            tm = rs[len(rs) // 2][0]; band = zoom_range(ep, tm, W, H); km = 1080 * 6371.0 / ep.cam(tm)[1][2]
            fails.append(f"[zoom-fit] {rs[0][0]:.1f}-{rs[-1][0]:.1f}s {nm}: {rs[0][1]} at camera {km:.1f} km wide; content-fit band at {tm:.1f}s = {band} km")
    return rows, fails
if __name__ == "__main__":
    import sys, os, importlib.util
    src = os.path.abspath(sys.argv[1]); os.chdir(os.path.dirname(src)); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sp = importlib.util.spec_from_file_location("ep_mod", src); E = importlib.util.module_from_spec(sp); sp.loader.exec_module(E)
    for t in [float(x) for x in sys.argv[2:]] or np.arange(0.5, E.TOT, 1.0):
        km = 1080 * 6371.0 / E.ep.cam(t)[1][2]; print(f"{t:5.1f}s camera {km:7.2f} km  band {zoom_range(E.ep, t)}")
