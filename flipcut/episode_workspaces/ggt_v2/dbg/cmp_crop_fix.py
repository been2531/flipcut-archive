"""Before/after crop framing check: the subpixel sampler must change *smoothness*,
not the frame's composition. Reports mean |delta| and the global translation of
the new crop relative to the old one (full-frame px, phase correlation)."""
import importlib.util

import numpy as np
from PIL import Image

import episode
import gv2
import plate

spec = importlib.util.spec_from_file_location(
    "plate_old", "/workspace/work/ggt_v2/_plate_old_tmp.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)

story, tl = episode.load()
cam = gv2.build_camera(story, tl)
for t in (0.0, 0.033, 0.5, 1.0, 2.6, 4.0, 7.5, 10.0, 13.0, 14.9):
    c = cam.at(t)
    a, b = old.crop(c), plate.crop(c)
    d = np.abs(np.asarray(a, np.float32) - np.asarray(b, np.float32))
    A = np.asarray(a.convert("L").resize((270, 480), Image.BILINEAR), np.float32)
    B = np.asarray(b.convert("L").resize((270, 480), Image.BILINEAR), np.float32)
    fa = np.fft.rfft2(A - A.mean())
    fb = np.fft.rfft2(B - B.mean())
    r = fa * np.conj(fb)
    r /= np.maximum(abs(r), 1e-9)
    cc = np.fft.irfft2(r)
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    hh, ww = cc.shape
    dx = ix if ix <= ww / 2 else ix - ww
    dy = iy if iy <= hh / 2 else iy - hh
    print(f"t={t:5.3f} plate={plate.which(c):12s} mean|d| {d.mean():5.2f} "
          f"p99 {np.percentile(d, 99):6.1f} shift dx {dx * 4.0:+.1f} dy {dy * 4.0:+.1f}")
