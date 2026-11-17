"""Grayscale bust cut-outs for medallion portraits (faction field + bust).

The ref4 faction medallion (`QA/refs` f_0121 / `assets/icons/ICON_SYSTEM_sheet.jpg`
section 2) puts a **cut-out bust** on the crimson octagon: the crimson field is
visible around the hair and shoulders, and the silhouette — not a rectangle —
is what meets the field. A square photo crop reads as a sticker, and a dark
uniform on a grey studio background leaves a light halo around the hair when a
plain threshold is used.

Pipeline per portrait
    1. bust crop from `data/medallion_crops.json` (head box → chin + shoulders)
    2. grabCut at native resolution, seeded with a definite-background border,
       a head ellipse and a torso trapezoid (multi-pass: 3 iterations, then a
       second pass on the eroded/dilated trimap)
    3. largest component + hole fill (uniforms have white decorations inside)
    4. **colour-line matting** inside the edge band: alpha and the foreground
       colour are solved together (I = aF + (1-a)B with F, B inpainted from each
       side), which removes the background halo / de-spills the hair edge
    5. grayscale, contrast, RGBA output cropped to the bust bbox

    python3 tools/cutout_portrait.py                  # all portraits with a head box
    python3 tools/cutout_portrait.py --only hirohito
    python3 tools/cutout_portrait.py --preview        # also write a sheet on crimson

Output: `assets/portraits/cut/<stem>_cut.png` (greyscale RGBA) and
`assets/portraits/cut/index.json` (head box as fractions of the cut image).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
from scipy import ndimage
from scipy.ndimage import binary_fill_holes

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

PORTRAITS = HERE / 'assets' / 'portraits'
OUT = PORTRAITS / 'cut'
SPEC = HERE / 'data' / 'medallion_crops.json'
FACE = HERE / 'data' / 'fonts' / 'Montserrat-Bold.ttf'


# --------------------------------------------------------------------------- #
# crop plan
# --------------------------------------------------------------------------- #
def _bust_crop(src, head, side=1.42, below=1.62, above=0.34):
    """Tight bust crop: `side` x head width each way, `below` x head height to
    the shoulders' cut. Returns (box, head centre, head w, head h)."""
    W, H = src.size
    hx0, hy0, hx1, hy1 = [float(v) for v in head]
    hw, hh = (hx1 - hx0) * W, (hy1 - hy0) * H
    hcx, hcy = (hx0 + hx1) / 2 * W, (hy0 + hy1) / 2 * H
    x0 = max(0.0, hcx - hw * side)
    x1 = min(W, hcx + hw * side)
    y0 = max(0.0, hy0 * H - hh * above)
    y1 = min(H, hy1 * H + hh * below)
    return (int(x0), int(y0), int(x1), int(y1)), hcx, hcy, hw, hh


def _flood_background(a):
    """Deprecated helper kept for callers that still import it.

    Colour flood fill from the border leaks across smooth studio gradients in
    8-bit grey (a 94–99 % fill), so the cutout now seeds from the border band
    plus a head/torso core instead. See `_seed_mask`.
    """
    h, w = a.shape[:2]
    return np.zeros((h, w), bool)


def _box_core(h, w, box, core_box, scale=1.02):
    """Ellipse over `core_box` (fractions of the crop box), in work pixels."""
    bw = max(1.0, float(box[2] - box[0]))
    bh = max(1.0, float(box[3] - box[1]))
    x0, y0, x1, y1 = (core_box[0] * bw, core_box[1] * bh, core_box[2] * bw, core_box[3] * bh)
    m = np.zeros((h, w), np.uint8)
    cx = (x0 + x1) / 2.0 / bw
    cy = (y0 + y1) / 2.0 / bh
    rx = (x1 - x0) / 2.0 * scale / bw
    ry = (y1 - y0) / 2.0 * scale / bh
    cv2.ellipse(m, (int(cx * w), int(cy * h)), (max(2, int(rx * w)), max(2, int(ry * h))),
                0, 0, 360, 255, -1)
    return m > 0


def _head_core(h, w, hcx, hcy, hw, hh, box, scale=0.90):
    """Ellipse around the head box (slightly shrunk) — the bust's crown.

    grabCut keeps eating the top-right of a dark head against an equally dark
    backdrop (히로히토 머리 우측 상단 파임), so the head core is forced to full
    opacity after matting. The silhouette that the eye reads is the hair, and
    the hair is inside this box by construction.
    """
    core = np.zeros((h, w), np.uint8)
    bw = max(1.0, float(box[2] - box[0]))
    bh = max(1.0, float(box[3] - box[1]))
    cx = (hcx - box[0]) / bw
    cy = (hcy - box[1]) / bh
    rx = hw * 0.50 * scale / bw
    ry = hh * 0.50 * scale / bh
    cv2.ellipse(core, (int(cx * w), int(cy * h)), (max(2, int(rx * w)), max(2, int(ry * h))),
                0, 0, 360, 255, -1)
    return core > 0


def _seed_mask(a, hcx, hcy, hw, hh, box):
    """definite-FG seed (head, hair crown, torso) and definite-BG frame border.

    Every length here is expressed as a fraction of the **source crop box**, so
    the seed is independent of the working resolution (the old version divided
    source pixels by the downscaled working width, which inflated the head
    ellipse ~3x on a 2742 px portrait and made grabCut keep the backdrop).
    """
    h, w = a.shape[:2]
    bw_px = max(1.0, float(box[2] - box[0]))
    bh_px = max(1.0, float(box[3] - box[1]))
    seed = np.full((h, w), cv2.GC_PR_FGD, np.uint8)
    cx = (hcx - box[0]) / bw_px
    cy = (hcy - box[1]) / bh_px
    rx = hw * 0.44 / bw_px
    ry = hh * 0.44 / bh_px
    cv2.ellipse(seed, (int(cx * w), int(cy * h)),
                (max(3, int(rx * w)), max(3, int(ry * h))), 0, 0, 360, cv2.GC_FGD, -1)
    # hair crown: small core a little above the head centre, so the top of the
    # head is never dropped when hair and backdrop are both dark
    hy = (hcy - box[1] - hh * 0.20) / bh_px
    cv2.ellipse(seed, (int(cx * w), int(hy * h)),
                (max(2, int(rx * w * 0.66)), max(2, int(ry * h * 0.30))), 0, 0, 360,
                cv2.GC_FGD, -1)
    # torso / shoulders
    ty = (hcy - box[1] + hh * 0.62) / bh_px
    tw = hw * 0.92 / bw_px
    tb = hw * 1.55 / bw_px
    cv2.fillPoly(seed, [np.array([(int((cx - tw) * w), int(min(h - 1, ty * h))),
                                  (int((cx + tw) * w), int(min(h - 1, ty * h))),
                                  (int((cx + tb) * w), h),
                                  (int((cx - tb) * w), h)])], cv2.GC_FGD)
    # frame border: top/left/right are backdrop (the bust is cropped with air);
    # the bottom is left to the silhouette so shoulders are not sliced off
    b = max(2, int(0.015 * min(h, w)))
    border = np.zeros((h, w), bool)
    border[:b, :] = border[:, :b] = border[:, -b:] = True
    seed[border] = cv2.GC_BGD
    return seed


def _grabcut(a, seed, iters=5):
    """grabCut with an explicit GC_* trimap (1=BGD, 3=FGD, 2/0=probable)."""
    m = seed.astype(np.uint8)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    if (m == cv2.GC_FGD).sum() < 10 or (m == cv2.GC_BGD).sum() < 10:
        return (m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)
    cv2.grabCut(a, m, None, bgd, fgd, iters, cv2.GC_INIT_WITH_MASK)
    return (m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)


def _largest(mask):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    if n <= 1:
        return mask
    return lab == (1 + int(np.argmax(st[1:, 4])))


def _smooth_mask(mask, close=21, open_=9):
    al = mask.astype(np.uint8) * 255
    al = cv2.morphologyEx(al, cv2.MORPH_OPEN,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_, open_)))
    al = cv2.morphologyEx(al, cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    return binary_fill_holes(al > 127)


def _colour_line_matte(gray, mask, band=5):
    """Soft alpha + de-spilled foreground inside `band` px of the silhouette.

    Colour-line matting: with B (background) and F (foreground) estimated by
    inpainting each side of the mask, alpha = <I-B, F-B> / |F-B|^2 and the
    composite-corrected foreground is F' = (I - (1-a)B) / a. That removes the
    grey studio halo around dark hair without shrinking the silhouette.
    """
    hard = mask.astype(np.uint8) * 255
    inv = 255 - hard
    I = gray.astype(np.float32) / 255.0
    B = cv2.inpaint(gray, hard, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    F = cv2.inpaint(gray, inv, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    num = (I - B) * (F - B)
    den = (F - B) ** 2 + 1e-4
    alpha = np.clip(num / den, 0.0, 1.0)
    # only trust the solve near the silhouette; deep inside/outside use the mask
    er = cv2.erode(hard, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1,) * 2))
    di = cv2.dilate(hard, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1,) * 2))
    ring = (di > 127) & (er <= 127)
    a = mask.astype(np.float32)
    a = np.where(ring, alpha, a)
    a = cv2.GaussianBlur(a, (0, 0), 0.9)
    a = np.clip(a, 0.0, 1.0)
    # foreground colour recovery inside the ring (identity elsewhere)
    safe = np.maximum(a, 0.18)
    Fp = (I - (1.0 - a) * B) / safe
    Fp = np.clip(Fp, 0.0, 1.0)
    out = np.where(ring, Fp, I)
    return out.astype(np.float32), a.astype(np.float32), B


def _crown_restore(tgt, al, gray, box, hair, src_size, w, h):
    """Close a bright bite on the crown and repaint it with hair tone.

    히로히토's studio print has a specular streak at 2 o'clock on the hair that
    is as bright as the backdrop, so every matte leaves a notch in the
    silhouette (the head reads as if a piece of hair was bitten off). The bite
    is interior to the head, so it is safe to close inside the upper head dome
    only, and to give the filled pixels the median tone of the hair around
    them instead of the backdrop grey.
    """
    sx = w / max(1.0, float(box[2] - box[0]))
    sy = h / max(1.0, float(box[3] - box[1]))
    W0, H0 = src_size
    hx0 = (hair[0] * W0 - box[0]) * sx
    hx1 = (hair[2] * W0 - box[0]) * sx
    hy0 = (hair[1] * H0 - box[1]) * sy
    hy1 = (hair[3] * H0 - box[1]) * sy
    if hx1 - hx0 < 6 or hy1 - hy0 < 6:
        return None
    xlo = max(0, int(hx0) - 2)
    xhi = min(w, int(hx1) + 3)
    y0 = max(0, int(hy0))
    y1 = min(h, int(hy0 + (hy1 - hy0) * 0.92))    # crown only, never the ears
    if y1 - y0 < 6:
        return None
    solid = (al > 128)
    fill = np.zeros((h, w), bool)
    tone = np.zeros((h, w), np.uint8)
    max_ext = 14          # px a row may grow past its own edge (a bite, not a slab)
    prev_l = prev_r = None
    # The crown is convex: from the hairline down, the half-width of the head
    # can only grow. A row narrower than the one above is a matte bite (the
    # 2 o'clock highlight on this print is as bright as the studio backdrop).
    for y in range(y0, y1):
        seg = np.where(solid[y, xlo:xhi])[0]
        if seg.size == 0:
            continue
        l = xlo + int(seg[0])
        r = xlo + int(seg[-1])
        if prev_l is not None:
            l_ext = max(min(l, prev_l), l - max_ext)
            r_ext = min(max(r, prev_r), r + max_ext)
            if r_ext > r:
                fill[y, r + 1:r_ext + 1] = ~solid[y, r + 1:r_ext + 1]
                tone[y, r + 1:r_ext + 1] = tgt[y, max(0, r - 3):r + 1].mean()
            if l_ext < l:
                fill[y, l_ext:l] = ~solid[y, l_ext:l]
                tone[y, l_ext:l] = tgt[y, l:l + 4].mean()
            prev_l, prev_r = l_ext, r_ext
        else:
            prev_l, prev_r = l, r
    if not fill.any():
        return None
    out = tgt.copy()
    # keep the hair's own tone (a median filter here pulled the pale backdrop
    # into the crown and printed a grey slab beside the head)
    out[fill] = tone[fill]
    a = al.copy()
    a[fill] = 255
    return out, a, int(fill.sum())


def _near_outside(m, r=2):
    return ndimage.binary_dilation(~m.astype(bool), np.ones((3, 3), bool), iterations=r)


def _wall_clip(tgt, al, gray, hair, box, src_size, polys=None,
               tol=0.065, sd_max=0.032, grow_tol=0.12, grow_sd=0.050,
               max_depth=160, grow_iters=8):
    """Erase studio wall that the matte kept *inside* the bust silhouette.

    히로히토's full-length print is a vignetted studio plate: head and shoulders
    are surrounded by a smooth grey wall, and grabCut happily kept the wall in
    the two concave notches beside the head and along the open side of the
    torso. On a crimson field those patches read as a grey rectangle behind the
    head — the residual defect this pass exists to kill.

    The wall is smooth and locally identical to the backdrop, so it is found by
    comparing each inside pixel with the **nearest outside pixel** (distance
    transform index), plus a local-flatness test: real content — hair, brow,
    cheek, collar, braid — is either a different tone or textured, and the wall
    is neither. The core set must touch the silhouette edge (so an interior
    smooth patch is never punched), then it grows into the softer, shadowed
    wall next to the shoulders. The head (`hair` box) is protected: the hair is
    the darkest thing next to the wall and must never be shaved.

    polys: optional per-portrait `wall` list of polygons (fractions of the
    source image) for a portrait where the automatic test is not enough; their
    pixels are removed unconditionally.
    """
    h, w = gray.shape[:2]
    m = al > 127
    if not m.any():
        return tgt, al, 0
    sx = w / max(1.0, float(box[2] - box[0]))
    sy = h / max(1.0, float(box[3] - box[1]))
    prot = np.zeros((h, w), bool)
    if hair:
        W0, H0 = src_size
        x0 = int((hair[0] * W0 - box[0]) * sx)
        x1 = int((hair[2] * W0 - box[0]) * sx)
        y0 = int((hair[1] * H0 - box[1]) * sy)
        y1 = int((hair[3] * H0 - box[1]) * sy)
        if x1 > x0 and y1 > y0:
            prot[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = True
    I = gray.astype(np.float32) / 255.0
    dist, idx = ndimage.distance_transform_edt(m, return_indices=True)
    B = gray[tuple(idx)].astype(np.float32) / 255.0
    bg = np.abs(I - B)
    sd = np.sqrt(np.maximum(cv2.GaussianBlur(I * I, (0, 0), 2.0)
                            - cv2.GaussianBlur(I, (0, 0), 2.0) ** 2, 0.0))
    core = (bg < tol) & (sd < sd_max) & m & ~prot
    lab, n = ndimage.label(core)
    touch = set(np.unique(lab[_near_outside(m) & core])) - {0}
    rem = np.isin(lab, list(touch))
    if polys:
        W0, H0 = src_size
        for poly in polys:
            pm = np.zeros((h, w), np.uint8)
            pts = np.array([[(float(px) * W0 - box[0]) * sx,
                             (float(py) * H0 - box[1]) * sy] for px, py in poly], np.int32)
            cv2.fillPoly(pm, [pts], 255)
            rem |= (pm > 0) & m
    st = np.ones((3, 3), bool)
    for _ in range(grow_iters):
        more = (ndimage.binary_dilation(rem, st, iterations=2) & m & ~prot
                & (bg < grow_tol) & (sd < grow_sd) & (dist < max_depth))
        if not more.any():
            break
        rem = rem | more
    # the old silhouette rim: a 1–3 px band of backdrop/hair blend survives the
    # tests above (an edge is *textured*, so `sd` protects it) and shows up on
    # the crimson as a hair-thin crack tracing the old rectangle. Adjacent to
    # what we already removed, tone alone — and a faint alpha, which the hair
    # (fully opaque) never has — decides.
    for _ in range(4):
        rim = (ndimage.binary_dilation(rem, st, iterations=2) & m & ~prot
               & (bg < 0.10) & (al < 120))
        if not rim.any() or (rim & ~rem).sum() == 0:
            break
        rem = rem | rim
    n_rem = int(rem.sum())
    if not n_rem:
        return tgt, al, 0
    keep = cv2.GaussianBlur((~rem).astype(np.float32), (0, 0), 1.1)
    al = np.clip(al.astype(np.float32) * np.clip(keep, 0.0, 1.0), 0, 255).astype(np.uint8)
    # fringe: the old matte left a faint outline of the pre-clip silhouette
    # (a 4–8 px band at ~20 % alpha) outside the new one. An antialiased edge
    # always has solid pixels within 2 px; that band does not.
    solid = ndimage.binary_dilation(al > 200, st, iterations=2)
    al[(al < 90) & ~solid] = 0
    # floating specks: fragments of the old neck shadow that are no longer
    # attached to the bust. A bust is one silhouette, so anything far smaller
    # than the main component is debris.
    lab2, n2 = ndimage.label(al > 30)
    if n2 > 1:
        sizes = ndimage.sum(al > 30, lab2, range(1, n2 + 1))
        keep = {i + 1 for i, s in enumerate(sizes) if s >= 0.005 * max(sizes)}
        al[~np.isin(lab2, list(keep))] = 0
    return tgt, al, n_rem


def cutout(src_path: Path, head, refine=True, side=1.42, below=1.62, hair=None,
           crown_fix=True, wall=None, wall_tol=None, wall_sd=None, wall_grow_sd=None,
           wall_depth=None, box=None, trim=None):
    src = Image.open(src_path).convert('RGB')
    if box:
        # explicit bust box (source fractions). The head-derived crop is the
        # default, but a busy street backdrop can leave a bright wedge inside
        # the frame only on one side; a box cut inside it costs a shoulder
        # edge instead of a matte repair (measured on the MacArthur NARA print).
        W0, H0 = src.size
        bx = (max(0, int(round(float(box[0]) * W0))), max(0, int(round(float(box[1]) * H0))),
              min(W0, int(round(float(box[2]) * W0))), min(H0, int(round(float(box[3]) * H0))))
        hx0, hy0, hx1, hy1 = [float(v) for v in head]
        b_out = bx
        hcx, hcy = (hx0 + hx1) / 2.0 * W0, (hy0 + hy1) / 2.0 * H0
        hw, hh = (hx1 - hx0) * W0, (hy1 - hy0) * H0
    else:
        b_out, hcx, hcy, hw, hh = _bust_crop(src, head, side=side, below=below)
    box = b_out
    crop_full = ImageOps.grayscale(src.crop(box))
    # matting needs pixels, not a thumbnail: cap the long side at 1100 px
    sc = min(1.0, 1100.0 / max(crop_full.size))
    work = (crop_full.resize((max(16, int(crop_full.width * sc)), max(16, int(crop_full.height * sc))),
                             Image.LANCZOS) if sc < 1.0 else crop_full)
    gray = np.asarray(work, np.uint8)
    rgb3 = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    h, w = gray.shape[:2]

    seed = _seed_mask(rgb3, hcx, hcy, hw, hh, box)
    m = _grabcut(rgb3, seed, iters=5)
    m = _largest(m)
    # second pass: re-seed from the first mask (definite FG = eroded core,
    # definite BG = dilated outside) and let grabCut close the hairline gaps
    core = cv2.erode(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
    outside = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) == 0
    seed2 = np.zeros((h, w), np.uint8)
    seed2[:, :] = cv2.GC_PR_FGD
    seed2[core] = cv2.GC_FGD
    seed2[outside] = cv2.GC_BGD
    if refine and (seed2 == cv2.GC_FGD).sum() > 50:
        m2 = _grabcut(rgb3, seed2, iters=3)
        if m2.sum() > 0.35 * m.sum():     # never let the refine collapse the bust
            m = _largest(m2)
    m = _smooth_mask(m, close=max(9, int(0.012 * w)), open_=max(5, int(0.006 * w)))

    if refine:
        fg, alpha, Bg = _colour_line_matte(gray, m, band=max(3, int(0.006 * max(h, w))))
        g = np.clip(fg, 0, 1)
        g = np.clip((g - 0.5) * 1.30 + 0.5, 0, 1)          # contrast 1.30 around mid grey
        g = np.clip(g * 1.04, 0, 1)                        # brightness 1.04
        tgt = (g * 255).astype(np.uint8)
        al = (alpha * 255).astype(np.uint8)
        # keep the crown: inside the head core, any pixel that differs from the
        # estimated backdrop is hair/head, not background (forcing the whole
        # ellipse opaque painted a grey halo around the head)
        # crown guard: inside the *hair* box, a pixel that differs from the
        # inpainted backdrop is hair, not background — this is what stops the
        # top-right of the head being eaten by grabCut
        if hair:
            # `hair` is in SOURCE fractions (data/medallion_crops.json); _box_core
            # wants fractions of the crop box, so convert first — passing source
            # fractions put the crown guard in the wrong place entirely.
            W0, H0 = src.size
            bw_px = max(1.0, float(box[2] - box[0]))
            bh_px = max(1.0, float(box[3] - box[1]))
            hair_local = [((hair[0] * W0) - box[0]) / bw_px,
                          ((hair[1] * H0) - box[1]) / bh_px,
                          ((hair[2] * W0) - box[0]) / bw_px,
                          ((hair[3] * H0) - box[1]) / bh_px]
            core = _box_core(h, w, box, hair_local, scale=1.02)
            lum = gray.astype(np.float32) / 255.0
            # hair is *darker* than the backdrop: an absolute difference also
            # matched the bright backdrop itself and painted a pale block beside
            # the face (measured: coverage 0.526 -> 0.614)
            al[core & (lum < Bg - 0.04)] = 255
        if crown_fix and hair:
            got = _crown_restore(tgt, al, gray, box, hair, src.size, w, h)
            if got is not None:
                tgt, al, _n = got
        # studio wall kept inside the silhouette (히로히토 머리 옆 회색 판).
        # Opt-in per portrait (`"wall": true` in data/medallion_crops.json):
        # the test assumes a mid/dark studio backdrop, so a light-backdrop
        # portrait (트루먼, white studio) would have its white collar and
        # shirt read as wall. Only portraits where the defect was measured
        # turn it on.
        if wall:
            kw = {}
            if wall_tol:
                kw['tol'] = float(wall_tol)
            if wall_sd is not None:
                kw['sd_max'] = float(wall_sd)
            if wall_grow_sd is not None:
                kw['grow_sd'] = float(wall_grow_sd)
            if wall_depth is not None:
                kw['max_depth'] = int(wall_depth)
            tgt, al, wall_px = _wall_clip(tgt, al, gray, hair, box, src.size,
                                          polys=(wall if isinstance(wall, list) else None),
                                          **kw)
    else:                                                  # pragma: no cover - debug path
        tgt = np.asarray(gray, np.uint8)
        al = (m.astype(np.float32) * 255).astype(np.uint8)

    img = Image.fromarray(np.dstack([tgt, tgt, tgt, al]), 'RGBA')
    bb = img.getbbox()
    img = img.crop(bb)
    if trim:
        # straighten a bust edge: the matte can leave a ragged fringe of the
        # photograph's own border inside the silhouette (a busy backdrop the
        # wall clip cannot separate from a shoulder). Cropping it off costs the
        # outer 2–8 % of the bust and leaves a clean straight edge, which is
        # what a bust crop is; `trim` is [left, top, right, bottom] fractions.
        wpx, hpx = img.size
        t = [float(v) for v in trim]
        box2 = (int(round(t[0] * wpx)), int(round(t[1] * hpx)),
                wpx - int(round(t[2] * wpx)), hpx - int(round(t[3] * hpx)))
        if box2[2] - box2[0] > 16 and box2[3] - box2[1] > 16:
            img = img.crop(box2)
            bb = (bb[0] + box2[0], bb[1] + box2[1], bb[0] + box2[2], bb[1] + box2[3])
    wall_px = locals().get('wall_px', 0)
    # head box in cut-image fractions: convert source px → work px (kx, ky),
    # then subtract the bbox origin and divide by the cropped size
    kx = w / max(1.0, float(box[2] - box[0]))
    ky = h / max(1.0, float(box[3] - box[1]))
    hx0 = ((hcx - box[0] - hw / 2) * kx - bb[0]) / img.width
    hx1 = ((hcx - box[0] + hw / 2) * kx - bb[0]) / img.width
    hy0 = ((hcy - box[1] - hh / 2) * ky - bb[1]) / img.height
    hy1 = ((hcy - box[1] + hh / 2) * ky - bb[1]) / img.height
    info = dict(head=[round(hx0, 4), round(hy0, 4), round(hx1, 4), round(hy1, 4)],
                cut_box=list(bb), size=list(img.size), bust=box,
                alpha_px=int((np.asarray(img.split()[-1]) > 127).sum()),
                crown_filled_px=int((np.asarray(img.split()[-1]) > 127).sum()),
                wall_removed_px=int(wall_px),
                coverage=round(float((al > 127).mean()), 4))
    return img, info


# --------------------------------------------------------------------------- #
# preview sheet (crimson octagon, exactly how the medallion uses it)
# --------------------------------------------------------------------------- #
def _octagon(d, rim=0.03):
    S = 4
    D = d * S
    im = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    r = D * 0.5 - 2 * S
    c = D / 2
    k = r * 0.4142
    pts = [(c - k, c - r), (c + k, c - r), (c + r, c - k), (c + r, c + k),
           (c + k, c + r), (c - k, c + r), (c - r, c + k), (c - r, c - k)]
    dr.polygon(pts, fill=(161, 3, 18, 255), outline=(10, 10, 12, 230), width=max(1, S))
    return im.resize((d, d), Image.LANCZOS)


def preview_sheet(cuts, out_path, d=240, head_frac=0.55, head_top=0.13):
    pad = 18
    w = pad + len(cuts) * (d + pad)
    sheet = Image.new('RGB', (w, d + 2 * pad), (18, 19, 22))
    dr = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(FACE), 16) if FACE.is_file() else None
    for i, (name, img, info) in enumerate(cuts):
        med = _octagon(d)
        hx0, hy0, hx1, hy1 = info['head']
        hh = max(1e-3, (hy1 - hy0) * img.height)
        sc = (head_frac * d) / hh
        im = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
        x = pad + i * (d + pad) + int(d * 0.5 - (hx0 + hx1) / 2 * im.width)
        y = pad + int(head_top * d - hy0 * im.height)
        med.alpha_composite(im, (x - (pad + i * (d + pad)), y - pad))
        sheet.paste(med, (pad + i * (d + pad), pad), med)
        if font:
            dr.text((pad + i * (d + pad), d + pad - 2), name[:26], font=font, fill=(230, 230, 235))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=94)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default=None)
    ap.add_argument('--no-refine', action='store_true')
    ap.add_argument('--preview', action='store_true')
    args = ap.parse_args()
    doc = json.loads(SPEC.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    index, made = {}, []
    prev = json.loads((OUT / 'index.json').read_text()).get('portraits', {}) \
        if (OUT / 'index.json').is_file() else {}
    index.update(prev)
    for name, spec in (doc.get('portraits') or {}).items():
        if args.only and args.only not in name:
            continue
        src = PORTRAITS / name
        if not src.is_file() or not spec.get('head'):
            continue
        if spec.get('bust') is False:
            print(f'{name} skipped (not a head-and-shoulders bust)')
            continue
        img, info = cutout(src, spec['head'], refine=not args.no_refine,
                           side=float(spec.get('side') or 1.42), below=float(spec.get('below') or 1.62),
                           hair=spec.get('hair'), wall=spec.get('wall'),
                           wall_tol=spec.get('wall_tol'),
                           wall_sd=spec.get('wall_sd'),
                           wall_grow_sd=spec.get('wall_grow_sd'),
                           wall_depth=spec.get('wall_depth'),
                           box=spec.get('box'), trim=spec.get('trim'))
        out = OUT / (src.stem + '_cut.png')
        img.save(out)
        index[name] = info
        made.append((name, img, info))
        print(f'{name} -> {out.name} {info["size"]} head={info["head"]} '
              f'coverage={info["coverage"]} wall_removed={info["wall_removed_px"]}')
    (OUT / 'index.json').write_text(json.dumps({
        '_doc': 'Bust cut-outs (greyscale RGBA) + head box as fractions of the cut image.',
        'portraits': index,
        'method': 'bust crop → grabCut (border bg + head/torso fg, 2 passes) → largest '
                  'component + hole fill → colour-line matte with foreground recovery '
                  '(halo removal) → 1.30 contrast, 1.04 brightness',
    }, indent=2))
    if args.preview and made:
        p = preview_sheet(made, HERE / 'QA' / 'portrait_cut_preview.png')
        print('preview', p)


if __name__ == '__main__':
    main()
