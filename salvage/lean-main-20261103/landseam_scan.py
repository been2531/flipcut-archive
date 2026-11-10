"""landseam_scan.py [--pre] name [name...] -> JSON lines: Sentinel-2 swath/mosaic land-seam score per mosaic (lesson 2026-10-21 pass 10/11).
Windows: 9:16 crops at 2 scales (whole-mosaic fit + 3x3 half-size grid), each scored with streak_qc.land_steps v2 (score >4 = seam suspect,
>8 = clear seam).  --pre scores the mapr3 preclean-v5 result (BMNG land base + S2 high-pass, the render-time fix) instead of the raw jpg."""
import sys, os, json, numpy as np
sys.path.insert(0, "/workspace/lean_main/next6/eng_test/geo_template"); sys.path.insert(0, "/workspace/lean_main/next6/eng_test/remake/b1v3")
import streak_qc as SQ
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
M3 = "/workspace/next6/eng_test/maps3"
PRE = dict(chroma=4.0, sea=0.008, sea_px=40, dither=0.5, land_destripe=0.85, land_src="bmng", land_match=1.0, land_detail=1.0)
def windows(a):
    h, w = a.shape[:2]; out = []
    for frac in (1.0, 0.5):
        ww = int(min(w, h * 9 / 16) * frac); hh = int(ww * 16 / 9)
        xs = [0] if frac == 1.0 else np.linspace(0, w - ww, 3).astype(int); ys = [0] if frac == 1.0 else np.linspace(0, h - hh, 3).astype(int)
        if frac == 1.0: xs = [(w - ww) // 2]; ys = [(h - hh) // 2]
        for y in ys:
            for x in xs: out.append(((int(x), int(y), ww, hh), a[y:y + hh, x:x + ww]))
    return out
def score(name, pre=False, zmax=99):
    j = json.load(open(f"{M3}/{name}.json"))
    im = Image.open(f"{M3}/{name}.jpg").convert("RGB")
    sc = min(1.0, 4096 / max(im.size)); a = np.asarray(im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS) if sc < 1 else im)
    if pre:
        import mapr3
        P = dict(PRE, land_zmax=zmax)
        if sc < 1:   # preclean works on the full grid (bmng must match); run full then downsample
            full = mapr3.preclean(name, np.asarray(im), P); a = np.asarray(Image.fromarray(full).resize(a.shape[1::-1], Image.LANCZOS))
        else: a = mapr3.preclean(name, a, P)
    best = (0.0, None, None)
    for box, w in windows(a):
        r = SQ.land_steps(np.ascontiguousarray(np.asarray(Image.fromarray(w).resize((540, 960), Image.BILINEAR))))
        if r["step"] > best[0]: best = (r["step"], box, r["step_ang"])
    return dict(name=name, z=j.get("z"), src=j.get("src"), step=best[0], box=best[1], ang=best[2], pre=pre)
if __name__ == "__main__":
    args = sys.argv[1:]; pre = "--pre" in args; args = [x for x in args if x != "--pre"]
    for n in args:
        try: print(json.dumps(score(n, pre)), flush=True)
        except Exception as e: print(json.dumps(dict(name=n, err=str(e)[:200])), flush=True)
