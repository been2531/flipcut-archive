"""fc_seamatch (lesson t688u "Sea colour shifting teal<->navy across zoom layers"): per-layer water recolour applied inside the mosaic grade,
so every zoom layer's open water lands on ONE target colour (the same one the photo sea is matched to).  Additive shift on a soft water
mask keeps the texture.  spec grade.sea_match = {"target": [r,g,b], "layers": {"hormuz10_hr": 1.0, ...}} (k = 0..1 strength)."""
import hashlib, json, numpy as np
GUARD_VER = "t698u"   # (t698u) dark land (tundra, cliff shadow, lakes) no longer recoloured toward the sea target
def water_mask(a, guard=None):
    """soft water mask of raw mosaic a; guard (bool, same h,w): pixels that can never be water (Natural Earth land core)"""
    from scipy import ndimage as nd
    r, g, b = [a[..., i].astype(np.float32) for i in range(3)]; Y = 0.299 * r + 0.587 * g + 0.114 * b
    w = (b > r + 4) & (Y < 120)
    if guard is not None: w &= ~guard
    w = nd.binary_opening(w, iterations=2); w = nd.binary_closing(w, iterations=2)
    lab, n = nd.label(w)
    if n:
        sz = nd.sum(w, lab, range(1, n + 1)); keep = np.zeros(n + 1, bool); keep[1:] = sz > max(400, w.size * 2e-5); w = keep[lab]
    m = nd.gaussian_filter(w.astype(np.float32), 1.5)
    return m * (~guard) if guard is not None else m   # (t698u) the soft edge never bleeds into guarded land
def _guard(name, raw):
    try:
        import json as _j, gt, fc_actors as FA
        j = _j.load(open(f"{gt.M.M3}/{name}.json")); return FA.land_guard(name, j, raw.shape[0], raw.shape[1])
    except Exception: return None
def recolor(g, raw, target, k, name=None):
    m = water_mask(raw, _guard(name, raw) if name else None)
    if m.shape != g.shape[:2]:
        from PIL import Image; m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((g.shape[1], g.shape[0]), Image.BILINEAR)).astype(np.float32) / 255
    sel = m > 0.6
    if sel.sum() < 100: return g
    med = np.median(g[sel].reshape(-1, 3), 0); d = (np.asarray(target, np.float32) - med) * k
    return np.clip(g.astype(np.float32) + m[..., None] * d[None, None, :], 0, 255).astype(np.uint8)
def register(M, base, cfg):
    name = f"{base}sm{hashlib.sha1((json.dumps(cfg, sort_keys=True) + GUARD_VER).encode()).hexdigest()[:6]}"
    bf = M.GRADES.get(base) or {"clean1": M.grade_clean1, "clean2": M.grade_clean2}[base]
    M.GRADES[name] = bf
    for lay, k in cfg.get("layers", {}).items():
        M.GRADES[f"{name}:{lay}"] = (lambda a, k=k, lay=lay: recolor(bf(a), a, cfg["target"], k, lay))
    return name
