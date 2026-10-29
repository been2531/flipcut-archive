"""fc_landleak (lesson t698u "땅에도 바다 때문에 영향이 있는 것 같은데?"): preflight gate [land-sea-leak].
Measures whether any sea layer (photo sea SeaSurfaceFX, PhotoSeaIceFX) paints onto LAND, independently of the sea mask it audits:
  reference land (screen, per sample time) = per-layer CLEAR land (raw mosaic r >= b, i.e. not even ambiguous) OR the Natural Earth
  land core, composited with the same layer stack / zoom ramps the base map uses, eroded 2 px on screen (coast anti-aliasing).
  leak = pixels of that land where the actor's own coverage alpha > 0.15 (each sea actor drawn alone on a transparent surface).
FAIL when the leak covers > 0.2 % of on-screen land or any single leaked blob is >= 120 px (an 11x11 patch), at any sample.
Also [land-sea-leak] tint: the sea_match recolour (fc_seamatch) may not move NE-land-core pixels by > 1.5 levels (mean) on any layer."""
import math, os, numpy as np, skia

SEA_TYPES = ("SeaSurfaceFX", "PhotoSeaIceFX")
_LI = {}
def _land_img(name, fe):
    import fc_actors as FA, json
    from PIL import Image as _I; from scipy import ndimage as _nd; _I.MAX_IMAGE_PIXELS = None
    k = (name, fe)
    if k not in _LI:
        M = FA.M; j = json.load(open(f"{M.M3}/{name}.json")); im = _I.open(f"{M.M3}/{name}.jpg").convert("RGB")
        kk = min(1.0, 2048 / max(im.size))
        if kk < 1: im = im.resize((max(1, int(im.width * kk)), max(1, int(im.height * kk))), _I.BILINEAR)
        a = np.asarray(im).astype(np.int16); h, w = a.shape[:2]
        clear = (a[..., 0] >= a[..., 2]) | FA.land_guard(name, j, h, w)
        clear = _nd.binary_erosion(clear, iterations=1)
        al = np.full((h, w), 255, np.float32)
        if fe > 0:
            fx = np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / (fe * w), 0, 1); fy = np.clip(np.minimum(np.arange(h), h - 1 - np.arange(h)) / (fe * h), 0, 1)
            al = 255 * np.outer(fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx))
        a8 = al.astype(np.uint8); g = (clear * a8).astype(np.uint8)
        _LI[k] = skia.Image.fromarray(np.ascontiguousarray(np.dstack([g, g, g, a8])), colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps()
    return _LI[k]

def ref_land(view):
    """bool (H,W) reference land on screen for view"""
    import fc_actors as FA
    from scipy import ndimage as _nd
    M = FA.M; W, H = FA.W, FA.H
    sf = skia.Surface(W, H); c = sf.getCanvas(); L = M.layers(); cx, cy, sc = view[:3]
    c.clear(skia.ColorBLACK)
    c.save(); c.translate(W / 2, M.CY); c.scale(sc, -sc); c.translate(-cx, -cy)
    half = (W / 2) / sc; offs = [o for o in (-2 * math.pi, 0, 2 * math.pi) if cx + half > -math.pi + o and cx - half < math.pi + o]
    alphas = [(1.0 if a == 0 else M.zw(sc, a, b)) for nm, a, b, fe in M.LAYER_SPEC]
    first = 0
    for i in range(len(M.LAYER_SPEC) - 1, 0, -1):
        if alphas[i] >= 1.0 and M._covers(L[M.LAYER_SPEC[i][0]], M.LAYER_SPEC[i][3], cx, cy, sc): first = i; break
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    for i, (nm, a, b, fe) in enumerate(M.LAYER_SPEC):
        if i < first or alphas[i] <= 0.003: continue
        l = L[nm]; img = _land_img(nm, fe); p = skia.Paint(); p.setAlphaf(alphas[i])
        for o in offs:
            r = skia.Rect(l["x0"] + o, l["ybot"], l["x1"] + o, l["ytop"])
            c.save(); c.translate(r.left(), r.bottom()); c.scale(r.width() / img.width(), -r.height() / img.height()); c.drawImage(img, 0, 0, samp, p); c.restore()
    c.restore()
    land = sf.makeImageSnapshot().toarray()[..., 0] > 230
    return _nd.binary_erosion(land, iterations=2)

def actor_alpha(a, view, t):
    import fc_actors as FA
    sf = skia.Surface(FA.W, FA.H); c = sf.getCanvas(); c.clear(skia.Color4f(0, 0, 0, 0))
    lab = getattr(a, "label", None)
    if lab is not None: a.label = None            # pill labels are graphics, not sea
    try: a.draw(c, view, t)
    finally:
        if lab is not None: a.label = lab
    return sf.makeImageSnapshot().toarray()[..., 3].astype(np.float32) / 255.0

def audit(ep, times, frac_max=0.002, blob_max=120, ymax=1060):
    """returns (rows, fails).  rows: [dict(t, actor, frac, blob, land_px)]"""
    from scipy import ndimage as _nd
    acts = [a for a in ep.actors if type(a).__name__ in SEA_TYPES]
    rows, fails = [], []
    if not acts: return rows, fails
    for t in times:
        live = [a for a in acts if a.env(t)]
        if not live: continue
        view = ep.cam(t)[1]
        if not (isinstance(view, tuple) and len(view) >= 3): continue
        land = ref_land(view); land[ymax:] = False       # graphics zone only (captions band below is UI)
        n = int(land.sum())
        if n < 500: continue
        for a in live:
            al = actor_alpha(a, view, t); lk = (al > 0.15) & land
            lab, nb = _nd.label(lk); blob = int(np.bincount(lab.ravel())[1:].max()) if nb else 0
            fr = float(lk.sum()) / n
            nm = f"{type(a).__name__}#{getattr(a, 'tag', '')}"
            rows.append(dict(t=round(t, 2), actor=nm, frac=round(fr, 5), blob=blob, land_px=n))
            if fr > frac_max or blob >= blob_max:
                ys, xs = np.nonzero(lab == (1 + int(np.argmax(np.bincount(lab.ravel())[1:])))) if nb else ([0], [0])
                fails.append(f"t={t:.1f}s {nm}: sea over land {fr*100:.2f} % of land, largest blob {blob} px near ({int(np.mean(xs))},{int(np.mean(ys))})")
    return rows, fails

def tint_audit(M, max_shift=1.5):
    """sea_match recolour must not move NE land-core pixels; returns (rows, fails)"""
    import fc_actors as FA, json
    from PIL import Image as _I; _I.MAX_IMAGE_PIXELS = None
    rows, fails = [], []
    g = M.GRADE or ""
    for key, fn in list(M.GRADES.items()):
        if not key.startswith(g + ":"): continue
        lay = key.split(":", 1)[1]
        try:
            j = json.load(open(f"{M.M3}/{lay}.json")); im = _I.open(f"{M.M3}/{lay}.jpg").convert("RGB")
        except Exception: continue
        kk = 1024 / max(im.size); im = im.resize((max(1, int(im.width * kk)), max(1, int(im.height * kk))), _I.BILINEAR)
        a = np.asarray(im); h, w = a.shape[:2]
        core = FA.land_guard(lay, j, h, w)
        if core.sum() < 200: continue
        base = M.GRADES.get(g); b0 = base(a) if base else a; b1 = fn(a)
        d = float(np.abs(b1.astype(np.float32) - b0.astype(np.float32))[core].mean())
        rows.append(dict(layer=lay, land_shift=round(d, 2)))
        if d > max_shift: fails.append(f"sea_match recolour shifts land on {lay} by {d:.2f} levels (> {max_shift})")
    return rows, fails
