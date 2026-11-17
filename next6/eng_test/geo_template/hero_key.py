"""hero_key.py — chroma-key a GenerateImage hero sprite shot on pure #00FF00 into a cropped RGBA hero_lib PNG.
    python3 hero_key.py <in.jpg> <out.png> [--pad 6]
Key = pixels close to the background green AND connected to the border (flood fill), so dull-green deck paint survives;
edge despill pulls residual green toward the neighbour average; 1.2 px feathered alpha.  Prints flat-fill share (L022 gate)."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
def key(src, dst, pad=6):
    a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bg = np.median(a[:8].reshape(-1, 3), 0)
    greenness = g - np.maximum(r, b)
    cand = (greenness > 0.45 * (bg[1] - max(bg[0], bg[2]))) & (g > 120)
    lab, _ = nd.label(cand); border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    bgm = np.isin(lab, list(border))
    bgm = nd.binary_closing(bgm, iterations=2) | bgm
    alpha = 1.0 - nd.gaussian_filter(bgm.astype(np.float32), 1.2)
    alpha[bgm] = np.minimum(alpha[bgm], 0.0)
    # despill on the fringe: clamp g to max(r,b)+small
    fr = (alpha > 0) & (nd.binary_dilation(bgm, iterations=4))
    g2 = np.where(fr, np.minimum(g, np.maximum(r, b) * 1.04), g)
    out = np.dstack([r, g2, b, alpha * 255]).clip(0, 255).astype(np.uint8)
    ys, xs = np.where(alpha > 0.5); y0, y1, x0, x1 = max(ys.min() - pad, 0), ys.max() + pad, max(xs.min() - pad, 0), xs.max() + pad
    out = out[y0:y1 + 1, x0:x1 + 1]; Image.fromarray(out).save(dst)
    gL = out[..., :3].astype(float).mean(-1); m = out[..., 3] > 200
    mu = nd.uniform_filter(gL, 5); sd = np.sqrt(np.maximum(nd.uniform_filter(gL * gL, 5) - mu * mu, 0))
    print(f"{dst}: {out.shape[1]}x{out.shape[0]} flat_frac={float((sd[m] < 1.5).mean()):.3f}")
if __name__ == "__main__":
    pad = int(sys.argv[sys.argv.index("--pad") + 1]) if "--pad" in sys.argv else 6
    key(sys.argv[1], sys.argv[2], pad)
