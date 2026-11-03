"""mosaic_hr.py z name lon0 lat0 lon1 lat1 [src=esri] [oversample_dz=1] [unsharp=1.15]
High-resolution satellite tile fetcher + compositor (user directive 2026-10-26).
Pulls tiles at z_fetch = z + oversample_dz (up to z=18). Default src is commercial-OK (usgs+s2y16); Esri / EOX 2018+ only via explicit non-release flag.
plate, resamples cleanly with Image.LANCZOS to target plate resolution (2K-5K px), applies a subtle unsharp mask so deep
zooms into buildings/facilities/streets stay razor-sharp, and computes Laplacian variance & edge gradient in <name>.json.
Also supports hybrid fallback: if a high-zoom tile is missing or soft (< threshold), falls back to the secondary source."""
import os, sys, json, math, subprocess, concurrent.futures as cf, numpy as np
from PIL import Image, ImageFilter, ImageEnhance
from scipy import ndimage as nd

Image.MAX_IMAGE_PIXELS = None
D = os.path.dirname(os.path.abspath(__file__))
os.chdir(D)

import fetch2

def tx(lon, z): return int((lon + 180.0) / 360.0 * (2 ** z))
def ty(lat, z):
    r = math.radians(lat)
    return int((1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0 * (2 ** z))

def sharpness_metrics(rgb_arr):
    im = Image.fromarray(rgb_arr).convert("L")
    a = np.asarray(im, dtype=np.float32)
    lap = nd.laplace(a)
    gx, gy = np.gradient(a)
    eg = np.hypot(gx, gy)
    bh, bw = max(1, a.shape[0] // 8), max(1, a.shape[1] // 8)
    lvars = [float(lap[r*bh:(r+1)*bh, c*bw:(c+1)*bw].var()) for r in range(8) for c in range(8)]
    egs = [float(eg[r*bh:(r+1)*bh, c*bw:(c+1)*bw].mean()) for r in range(8) for c in range(8)]
    return dict(
        lap_var_p85=round(float(np.percentile(lvars, 85)), 1),
        edge_grad_p85=round(float(np.percentile(egs, 85)), 2),
        lap_var_mean=round(float(lap.var()), 1),
        edge_grad_mean=round(float(eg.mean()), 2),
    )

def build_hr(z, name, lon0, lat0, lon1, lat1, src="usgs+s2y16", dz=1, unsharp_pct=115, vivid_k=1.18, green_push=6.0):
    z = int(z)
    dz = int(dz)
    zf = min(18, z + dz)
    srcs = [s.strip() for s in src.split("+") if s.strip()]
    primary = srcs[0]
    fallbacks = srcs[1:] + (["s2y20", "s2"] if primary not in ("s2y20", "s2") else [])

    X0, X1 = tx(lon0, zf), tx(lon1, zf)
    Y0, Y1 = ty(lat1, zf), ty(lat0, zf)
    # Cap tile grid so a single mosaic stays within ~24x24 tiles (6144x6144 raw)
    while (X1 - X0 + 1) * (Y1 - Y0 + 1) > 576 and zf > z:
        zf -= 1
        X0, X1 = tx(lon0, zf), tx(lon1, zf)
        Y0, Y1 = ty(lat1, zf), ty(lat0, zf)

    jobs = [(primary, zf, x, y) for x in range(X0, X1 + 1) for y in range(Y0, Y1 + 1)]
    with cf.ThreadPoolExecutor(8) as ex:
        list(ex.map(fetch2.job, jobs))

    H_raw = (Y1 - Y0 + 1) * 256
    W_raw = (X1 - X0 + 1) * 256
    out = np.zeros((H_raw, W_raw, 3), np.uint8)
    miss = 0
    for x in range(X0, X1 + 1):
        for y in range(Y0, Y1 + 1):
            ext = fetch2.URL[primary][1]
            p = f"tiles/{primary}/{zf}/{x}_{y}.{ext}"
            tile_im = None
            if os.path.exists(p) and os.path.getsize(p) > 400:
                try:
                    tile_im = np.asarray(Image.open(p).convert("RGB"))
                except Exception:
                    tile_im = None
            # Hybrid fallback if missing or blank/corrupt
            if tile_im is None or tile_im.std() < 1.5:
                for fb in fallbacks:
                    if fb not in fetch2.URL: continue
                    z_fb = min(zf, 14 if fb.startswith("s2") else 16)
                    scale_fb = 2 ** (zf - z_fb)
                    xf, yf = x // scale_fb, y // scale_fb
                    fetch2.job((fb, z_fb, xf, yf))
                    p_fb = f"tiles/{fb}/{z_fb}/{xf}_{yf}.{fetch2.URL[fb][1]}"
                    if os.path.exists(p_fb) and os.path.getsize(p_fb) > 300:
                        try:
                            im_fb = Image.open(p_fb).convert("RGB")
                            rx = (x % scale_fb) * (256 // scale_fb)
                            ry = (y % scale_fb) * (256 // scale_fb)
                            sub = im_fb.crop((rx, ry, rx + 256 // scale_fb, ry + 256 // scale_fb)).resize((256, 256), Image.LANCZOS)
                            tile_im = np.asarray(sub)
                            break
                        except Exception:
                            pass
            if tile_im is None:
                miss += 1
                tile_im = np.full((256, 256, 3), (18, 42, 72), np.uint8)
            out[(y - Y0) * 256:(y - Y0 + 1) * 256, (x - X0) * 256:(x - X0 + 1) * 256] = tile_im

    pil_im = Image.fromarray(out)
    # If raw plate exceeds 4608 px on longest side, Lanczos-downsample to clean 2K/4K plate
    max_side = max(W_raw, H_raw)
    if max_side > 4608:
        sc = 4096.0 / max_side
        pil_im = pil_im.resize((int(round(W_raw * sc)), int(round(H_raw * sc))), Image.LANCZOS)
    elif zf > z and max_side >= 1536:
        # Keep oversampled 2K-4K resolution directly (Lanczos anti-aliased)
        pass

    # Subtle unsharp mask for crisp building/road/coastline edges
    if unsharp_pct > 0:
        pil_im = pil_im.filter(ImageFilter.UnsharpMask(radius=1.15, percent=int(unsharp_pct), threshold=2))

    # Apply GGT vivid chroma balance so layer matches the ~0.47 saturation target
    if vivid_k != 1.0 or green_push != 0.0:
        ycc = np.asarray(pil_im.convert("YCbCr")).astype(np.float32)
        Y, Cb, Cr = ycc[..., 0], ycc[..., 1] - 128.0, ycc[..., 2] - 128.0
        olive = (Cb < 0) & (Cr > -4)
        Cr = np.where(olive, Cr - green_push * np.clip(-Cb / 12.0, 0, 1), Cr)
        Cb *= vivid_k
        Cr *= vivid_k
        Y = 128.0 + (Y - 128.0) * 1.06
        ycc_out = np.stack([np.clip(Y, 0, 255), np.clip(Cb + 128.0, 0, 255), np.clip(Cr + 128.0, 0, 255)], -1).astype(np.uint8)
        pil_im = Image.fromarray(ycc_out, "YCbCr").convert("RGB")

    rgb_final = np.asarray(pil_im)
    sh = sharpness_metrics(rgb_final)
    pil_im.save(f"{name}.jpg", quality=94)

    n = 256 * (2 ** zf)
    x0 = X0 * 256 / n * 2 * math.pi - math.pi
    x1 = (X1 + 1) * 256 / n * 2 * math.pi - math.pi
    ytop = math.pi - Y0 * 256 / n * 2 * math.pi
    ybot = math.pi - (Y1 + 1) * 256 / n * 2 * math.pi
    meta = dict(
        x0=x0, x1=x1, ytop=ytop, ybot=ybot,
        w=rgb_final.shape[1], h=rgb_final.shape[0],
        z=z, z_fetch=zf, src=src, sharp=sh
    )
    json.dump(meta, open(f"{name}.json", "w"), indent=1)
    print(f"[mosaic_hr] {name}: z={z} (fetched z={zf}, src={src}) size={rgb_final.shape[1]}x{rgb_final.shape[0]} miss={miss} sharp={sh}", flush=True)
    return meta

if __name__ == "__main__":
    z_ = int(sys.argv[1])
    nm_ = sys.argv[2]
    lo0, la0, lo1, la1 = map(float, sys.argv[3:7])
    src_ = sys.argv[7] if len(sys.argv) > 7 else "usgs+s2y16"
    dz_ = int(sys.argv[8]) if len(sys.argv) > 8 else 1
    us_ = int(sys.argv[9]) if len(sys.argv) > 9 else 115
    vk_ = float(sys.argv[10]) if len(sys.argv) > 10 else 1.18
    gp_ = float(sys.argv[11]) if len(sys.argv) > 11 else 6.0
    build_hr(z_, nm_, lo0, la0, lo1, la1, src=src_, dz=dz_, unsharp_pct=us_, vivid_k=vk_, green_push=gp_)
