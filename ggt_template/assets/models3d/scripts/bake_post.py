"""Crop a bake to its ink, add a thin dark rim (map readability), cap to N px.

python3 bake_post.py in.png out.png [--max 384] [--rim 2]
The shadow catcher leaves a soft shadow in alpha; the rim follows only the
model's opaque ink, never the shadow.
"""
import sys, argparse
import numpy as np
from PIL import Image, ImageFilter

def post(src, dst, max_px=384, rim=2, pad=6):
    im = Image.open(src).convert("RGBA")
    a = np.asarray(im)
    lum0 = a[:, :, :3].astype(np.float32).mean(2)
    ys, xs = np.nonzero((a[:, :, 3] > 200) & (lum0 > 8))      # the model, not its shadow
    if len(xs) == 0:
        raise SystemExit(f"empty {src}")
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    hh = y1 - y0
    # keep a short contact shadow (key light is upper-left -> shadow falls right/down)
    box = (max(0, x0 - pad), max(0, y0 - pad),
           min(im.width, x1 + pad + int(0.22 * hh) + 1), min(im.height, y1 + pad + int(0.06 * hh) + 1))
    im = im.crop(box)
    # fade the cut shadow toward the right/bottom edges so no hard crop line shows
    arr = np.asarray(im).astype(np.float32)
    H_, W_ = arr.shape[:2]
    ink = (arr[:, :, 3] > 200) & (arr[:, :, :3].mean(2) > 8)
    fx = np.clip((W_ - 1 - np.arange(W_)) / max(1.0, 0.10 * W_), 0, 1)[None, :]
    fy = np.clip((H_ - 1 - np.arange(H_)) / max(1.0, 0.06 * H_), 0, 1)[:, None]
    arr[:, :, 3] = np.where(ink, arr[:, :, 3], arr[:, :, 3] * fx * fy)
    im = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
    k = min(1.0, max_px / max(im.size))
    if k < 1:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    if rim:
        arr = np.asarray(im).astype(np.float32)
        lum = arr[:, :, :3].mean(2)
        # model ink = alpha high AND not the pure-black shadow
        ink = ((arr[:, :, 3] > 200) & (lum > 8)).astype(np.uint8) * 255
        m = Image.fromarray(ink, "L").filter(ImageFilter.MaxFilter(2 * rim + 1)).filter(ImageFilter.GaussianBlur(0.6))
        rimL = Image.new("RGBA", im.size, (14, 16, 20, 0)); rimL.putalpha(m.point(lambda v: int(v * 0.55)))
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.alpha_composite(im)            # shadow first (it is part of im)
        out.alpha_composite(rimL)
        ink_im = im.copy(); ink_im.putalpha(Image.fromarray(ink, "L"))
        out.alpha_composite(ink_im)
        im = out
    im.save(dst, optimize=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--max", type=int, default=384); ap.add_argument("--rim", type=int, default=2)
    x = ap.parse_args(); post(x.src, x.dst, x.max, x.rim)
