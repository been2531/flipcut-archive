"""fc_seamatch (lesson t688u "Sea colour shifting teal<->navy across zoom layers"): per-layer water recolour applied inside the mosaic grade,
so every zoom layer's open water lands on ONE target colour (the same one the photo sea is matched to).  Additive shift on a soft water
mask keeps the texture.  spec grade.sea_match = {"target": [r,g,b], "layers": {"hormuz10_hr": 1.0, ...}} (k = 0..1 strength)."""
import hashlib, json, numpy as np
def water_mask(a):
    from scipy import ndimage as nd
    r, g, b = [a[..., i].astype(np.float32) for i in range(3)]; Y = 0.299 * r + 0.587 * g + 0.114 * b
    w = (b > r + 4) & (Y < 120)
    w = nd.binary_opening(w, iterations=2); w = nd.binary_closing(w, iterations=2)
    lab, n = nd.label(w)
    if n:
        sz = nd.sum(w, lab, range(1, n + 1)); keep = np.zeros(n + 1, bool); keep[1:] = sz > max(400, w.size * 2e-5); w = keep[lab]
    return nd.gaussian_filter(w.astype(np.float32), 1.5)
def recolor(g, raw, target, k):
    m = water_mask(raw)
    if m.shape != g.shape[:2]:
        from PIL import Image; m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((g.shape[1], g.shape[0]), Image.BILINEAR)).astype(np.float32) / 255
    sel = m > 0.6
    if sel.sum() < 100: return g
    med = np.median(g[sel].reshape(-1, 3), 0); d = (np.asarray(target, np.float32) - med) * k
    return np.clip(g.astype(np.float32) + m[..., None] * d[None, None, :], 0, 255).astype(np.uint8)
def register(M, base, cfg):
    name = f"{base}sm{hashlib.sha1(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:6]}"
    bf = M.GRADES.get(base) or {"clean1": M.grade_clean1, "clean2": M.grade_clean2}[base]
    M.GRADES[name] = bf
    for lay, k in cfg.get("layers", {}).items():
        M.GRADES[f"{name}:{lay}"] = (lambda a, k=k: recolor(bf(a), a, cfg["target"], k))
    return name
