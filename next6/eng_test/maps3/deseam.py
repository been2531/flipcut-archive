"""deseam.py — default land-seam step for every (re)generated mosaic (lesson 2026-10-21 pass 10/11, made default 2026-11-03).
The fix itself is mapr3.preclean v5 (land_src='bmng': NASA Blue Marble NG land base, mean matched to S2, S2 high-pass detail) plus the
high-zoom tone match (land_hz_m).  Both need maps3/<name>_bmng.jpg on EXACTLY the mosaic's pixel grid - if it is missing or stale the
render-time fix is silently skipped (the 2026-11-03 regression: regenerated mosaics had no / mismatched _bmng.jpg).
  ensure_bmng(name)  -> (re)build <name>_bmng.jpg when missing, wrong size, or older than <name>.jpg
  band_score(name)   -> swath-band residual score of the RAW mosaic vs BMNG (QC; >= BAND_FAIL = visible seams)
CLI: python deseam.py [--score] name [name...]"""
import os, sys, json, math, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
D = os.path.dirname(os.path.abspath(__file__))
BAND_FAIL = 6.0
def bmng_ok(name):
    f, j = f"{D}/{name}_bmng.jpg", f"{D}/{name}.jpg"
    if not (os.path.exists(f) and os.path.exists(j)): return False
    if os.path.getmtime(f) < os.path.getmtime(j): return False
    m = json.load(open(f"{D}/{name}.json"))
    with Image.open(f) as a: return a.size == (m["w"], m["h"])
def ensure_bmng(name):
    if bmng_ok(name): return "ok"
    sys.path.insert(0, D); import bmng
    f = f"{D}/{name}_bmng.jpg"
    if os.path.exists(f):   # never overwrite without a backup
        bk = f"{D}/_bak_bmng"; os.makedirs(bk, exist_ok=True); os.replace(f, f"{bk}/{name}_bmng.jpg")
    bmng.build(name); return "built"
def _blur(x, s):
    from scipy import ndimage as nd
    return nd.gaussian_filter(x, s)
def band_score(name, which="raw", maxpx=1400, arr=None):
    """low-pass residual (mosaic - BMNG) on land at BMNG scale, then straight-band coherence across the frame height.
    arr: score this RGB array (same grid, e.g. a preclean result) instead of the raw jpg."""
    m = json.load(open(f"{D}/{name}.json"))
    a = Image.fromarray(arr) if arr is not None else Image.open(f"{D}/{name}.jpg").convert("RGB"); b = Image.open(f"{D}/{name}_bmng.jpg").convert("RGB")
    sc = min(1.0, maxpx / max(a.size)); sz = (max(64, int(a.width * sc)), max(64, int(a.height * sc)))
    A = np.asarray(a.resize(sz, Image.LANCZOS)).astype(np.float32); B = np.asarray(b.resize(sz, Image.LANCZOS)).astype(np.float32)
    LA = A @ np.array([.299, .587, .114], np.float32); LB = B @ np.array([.299, .587, .114], np.float32)
    r, g, bb = A[..., 0], A[..., 1], A[..., 2]
    land = ~((bb > r + 12) & (bb > g - 14)) & (LA > 18) & (LB > 18) & ~((LA > 200) & (A.max(-1) - A.min(-1) < 30))
    # BMNG native ~ 611 m/px at z8 (equator): smooth both to ~2 BMNG px so only low-frequency tone (swaths) remains
    mpp = (m["x1"] - m["x0"]) * 6378137 / sz[0] * math.cos(math.radians(_clat(m)))
    s = max(1.0, 1200.0 / mpp)
    w = _blur(land.astype(np.float32), s); res = (_blur((LA - LB) * land, s) / np.maximum(w, 1e-3))
    res = np.where(w > 0.6, res - np.median(res[w > 0.6]) if (w > 0.6).any() else res, np.nan)
    return dict(name=name, z=m.get("z"), band=_bands(res), smooth_px=round(s, 1))
def _clat(m): return math.degrees(2 * math.atan(math.exp((m["ytop"] + m["ybot"]) / 2)) - math.pi / 2)
def _bands(res, angles=tuple(range(-34, 35, 2))):
    """max over angles of the straight-band amplitude: column means of the sheared residual in 3 vertical thirds, high-passed; all
    thirds must agree in sign (a swath crosses the whole frame).  8-bit luma units."""
    h, w = res.shape; best = 0.0
    if h < 30 or w < 30: return 0.0
    hp = max(4, w // 14); yy = np.arange(h)[:, None]; xx = np.arange(w)[None, :]
    for a in angles:
        sh = np.round(np.tan(np.radians(a)) * (yy - h / 2)).astype(int); ix = np.clip(xx + sh, 0, w - 1); ok = (xx + sh >= 0) & (xx + sh < w)
        R = np.where(ok, res[yy, ix], np.nan); P = []
        for y0, y1 in ((0, h // 3), (h // 3, 2 * h // 3), (2 * h // 3, h)):
            blk = R[y0:y1]; n = (~np.isnan(blk)).sum(0); p = np.nanmean(np.where(n[None] >= 0.5 * (y1 - y0), blk, np.nan), 0) if True else None
            fill = np.where(np.isnan(p), np.nanmean(p) if np.isfinite(p).any() else 0.0, p)
            k = np.ones(2 * hp + 1) / (2 * hp + 1); lo = np.convolve(np.pad(fill, hp, mode="edge"), k, "valid")
            P.append(np.where(np.isnan(p), np.nan, fill - lo))
        P = np.stack(P)
        if np.isnan(P).all(): continue
        with np.errstate(all="ignore"):
            same = (np.nanmin(np.sign(P), 0) == np.nanmax(np.sign(P), 0)) & ~np.isnan(P).any(0)
            v = np.where(same, np.nanmin(np.abs(P), 0), 0.0)
        v[:hp] = 0; v[-hp:] = 0; best = max(best, float(np.nanmax(v)))
    return round(best, 2)
if __name__ == "__main__":
    args = sys.argv[1:]; sc_ = "--score" in args; args = [x for x in args if x != "--score"]
    for n in args:
        try:
            st = ensure_bmng(n); out = dict(name=n, bmng=st)
            if sc_: out.update(band_score(n))
            print(json.dumps(out), flush=True)
        except Exception as e: print(json.dumps(dict(name=n, err=str(e)[:200])), flush=True)

FIX = dict(chroma=4.0, sea=0.008, sea_px=40, dither=0.5, land_destripe=0.85, land_src="bmng", land_match=1.0, land_detail=1.0, land_hz_m=1200)
def fixed(name):
    """render-time fix result for this mosaic (mapr3.preclean with the default FlipCut grade preclean + land_hz_m)"""
    sys.path.insert(0, "/workspace/next6/eng_test/remake/b1v3"); import mapr3
    return mapr3.preclean(name, np.asarray(Image.open(f"{D}/{name}.jpg").convert("RGB")), FIX)
