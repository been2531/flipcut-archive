"""fc_place — AUTHORING-TIME text placement (t721u: "글자 좀 가리지마 그래픽이든 뭐든" + "처음 제작할 때 부터 잘해야한다니까?").
For a text actor (CountryLabel / BigNum / ...), searches screen offsets (s.off) so that over its whole life the glyph zone (+pad) sits
on clear map: no glows, outlines, fills, routes, icons, ships or wakes underneath (raw, pre-knock-out alpha), fully inside the safe area
(48 px margins, y <= 1060), not on other text, and as close to its anchor as possible (numbers stay ON the thing they describe).
Quarter-res and analytic: the text is rendered once per sample and translated; graphics once per sample.
  CLI: python fc_place.py ep_ggt.py "26 M HIGH" "GATUN LAKE" ...  -> prints the suggested off=[dx, dy] per text (paste into the spec)
  API: suggest(ep, actor) -> (off, cost, overlap_frac)"""
import numpy as np, skia
SC = 0.25; SAFE = (max(48, round(0.05 * 1080)), round(0.065 * 1920), min(1032, round(0.95 * 1080)), 1060);   # (SAFE = qc_kit.SAFE Shorts UI box + 48 px rule + y<=1060)
PAD = 14
def _mask(acts, view, t, W, H, sc=SC, text=False):
    w, h = int(3 * W * sc), int(3 * H * sc); sf = skia.Surface(w, h); c = sf.getCanvas(); c.clear(skia.Color4f(0, 0, 0, 0))
    c.translate(W * sc, H * sc); c.scale(sc, sc)
    for a in acts:
        ld = getattr(a, "leader", None) if text else None
        if ld: a.leader = None
        try: a.draw(c, view, t)
        except Exception: pass
        finally:
            if ld: a.leader = ld
    return sf.makeImageSnapshot().toarray()[..., 3] > (90 if text else 60)
def suggest(ep, actor, n=5, rx=(-480, 480), ry=(-640, 400), step=40, W=1080, H=1920, w_dist=0.00035):
    import fc_keepout as KO, fc_capgate as CG
    ts = np.linspace(actor.t0 + 0.35, max(actor.t0 + 0.4, actor.t1 - 0.1), n); o0 = list(getattr(actor, "off", (0, 0)) or (0, 0))
    actor.off = [0, 0]; S = []
    for t in ts:
        v = ep.cam(t)[1]; live = [a for a in ep.actors if a is not actor and getattr(a, "layer", "map") == "map" and CG._on(a, t) and KO.kind(a) != "base"]
        g = _mask(live, v, t, W, H)
        tm = _mask([actor], v, t, W, H, text=True)
        p = int(PAD * SC); tm = np.pad(tm, p)[:, :]; from scipy.ndimage import binary_dilation as BD
        tm = BD(tm, iterations=p)[p:-p, p:-p] if p else tm
        S.append((g, tm))
    actor.off = o0
    ox, oy = int(W * SC), int(H * SC); best = None
    sx0, sy0, sx1, sy1 = [int(v * SC) for v in SAFE]
    for dy in range(ry[0], ry[1] + 1, step):
        for dx in range(rx[0], rx[1] + 1, step):
            ix, iy = int(dx * SC), int(dy * SC); ov = 0.0; bad = False
            for g, tm in S:
                ys, xs = np.nonzero(tm)
                if not len(xs): continue
                xs2, ys2 = xs + ix - ox, ys + iy - oy
                if xs2.min() < sx0 or xs2.max() > sx1 or ys2.min() < sy0 or ys2.max() > sy1: bad = True; break
                ov = max(ov, float(g[ys + iy, xs + ix].mean()))
            if bad: continue
            cost = ov + w_dist * float(np.hypot(dx, dy)) ** 1.0 * 0.01 * 100
            if best is None or cost < best[1]: best = ([dx, dy], round(cost, 4), round(ov, 4))
    return best
if __name__ == "__main__":
    import sys, os, importlib.util
    src = os.path.abspath(sys.argv[1]); os.chdir(os.path.dirname(src)); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sp = importlib.util.spec_from_file_location("ep_mod", src); E = importlib.util.module_from_spec(sp); sp.loader.exec_module(E)
    for name in sys.argv[2:]:
        for a in E.ep.actors:
            if getattr(a, "txt", None) == name: print(f"{name:16s} t {a.t0:.2f}-{a.t1:.2f}  current off {getattr(a, 'off', None)}  ->  suggest off/cost/overlap {suggest(E.ep, a)}")
