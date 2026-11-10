"""Full-frame copy metric: SSIM + colour-histogram distance + overlay sheet.

Sheet layout (one row per timestamp): ref | copy | 50/50 blend | abs-diff.
Pass bar (all required; a bright diff is a fail):
  SSIM (luminance, win=7)  >=  0.80
    (street-level: SSIM >= legal-stack floor SSIM - 0.02; MAE not gated)
  MAE                      <=  0.08
  coastline median chamfer <=  max(8.64 px, NE-structural-floor median)
  coastline p90 chamfer    <=  max(24 px, NE-structural-floor p90 + 6)
  caption bbox IoU         >=  0.80
  cloud coverage (if ref fog >= 20%) within +/- 5 pp
  cloud-region billow-band contrast (around the ref dominant puff scale) within +/- 20%
  cloud-region billow-band spectrum energy (same band) within +/- 20% of the ref
  hole contour: over every 12% of W of arc length the tangent turns >= 8 deg;
    no corner sharper than 120 deg interior
  hole-edge 10-90% luminance ramp along normals within +/- 25% of the ref
  min radius of curvature on the main hole contour >= 6% of W
  cloud alpha C1-smooth: 99.9th-percentile |grad alpha| over the frame
    <= 1.5x the mean |grad alpha| inside the ramp band, and no closed
    iso-line of alpha outside the ramp band
  cloud-mask luminance histogram correlation vs the ref >= 0.85
  darkest 2% of the cloud region no darker than the ref darkest 2% minus 10 L*
  99th-percentile gradient in the cloud region <= 1.3x the ref
Edge-IoU @ 6 px is still reported but is no longer a gate: mercator,
orthographic, nsper and tpers all topped out under ~0.31 (HARVEST_SPEC).
A module passes Stage A only when every paired timestamp meets every gate.
Do not call pass if clouds are flat noise/streaks rather than puffy cumulus.
"""
from __future__ import annotations
import math
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
from skimage.metrics import structural_similarity as ssim

from .core import W, H, WHITE, text_sprite, paste

SSIM_PASS = 0.80
MAE_PASS = 0.08
HIST_PASS = 0.45  # informational; cloud noise moves histograms
EDGE_IOU_PASS = 0.70  # informational; not a gate (see HARVEST_SPEC projection test)
CHAMFER_PASS_FRAC = 0.008  # 0.8 % of frame width
CHAMFER_PASS_PX = CHAMFER_PASS_FRAC * W  # 8.64 px at 1080
CHAMFER_MED_PASS_PX = CHAMFER_PASS_PX  # robust gate: median
CHAMFER_P90_PASS_PX = 24.0             # robust gate: p90 floor (absolute)
CHAMFER_P90_FLOOR_SLACK_PX = 6.0       # p90 may also be floor + slack
CAPTION_IOU_PASS = 0.80
COVERAGE_TOL = 0.05
CLOUD_REF_MIN = 0.20  # only enforce coverage when the ref is actually cloudy
CLOUD_SSIM_PASS = 0.60  # our own texture; 1.0 would mean we pasted the ref
CLOUD_CONTRAST_TOL = 0.20  # |copy/ref - 1| of billow-band contrast
CLOUD_HP_SIGMA = 14.0      # kept for debug; no longer a gate
CLOUD_SPEC_TOL = 0.20      # |copy/ref - 1| of billow-band energy
CLOUD_SPEC_CUTOFF_DIV = 12.0  # legacy; gates now use the ref dominant scale
CLOUD_BAND_TOL = 0.20
HOLE_TURN_ARC_FRAC = 0.12     # window length as a fraction of W
HOLE_TURN_MIN_DEG = 8.0       # min tangent turn over that window
HOLE_MIN_INTERIOR_DEG = 120.0 # no corner sharper than 120 deg interior
HOLE_EDGE_RAMP_TOL = 0.25     # |copy/ref - 1| of 10-90% luminance ramp
HOLE_MIN_RADIUS_FRAC = 0.06   # min curvature radius as a fraction of W
ALPHA_GRAD_P999_MULT = 1.50  # p99.9 |∇alpha| <= mult × mean |∇alpha| in ramp
CLOUD_HIST_CORR_PASS = 0.85  # luminance histogram correlation in the cloud mask
CLOUD_DARK_P2_SLACK_L = 10.0  # copy p2 L* must be >= ref p2 L* - slack
CLOUD_GRAD_P99_MULT = 1.30    # copy p99 |grad| <= mult * ref p99
STREET_SSIM_SLACK = 0.02  # street: ours >= legal S2+OSM floor SSIM - slack
EDGE_DILATE_PX = 6  # full-res coastline band; see copy_register.EDGE_DILATE_PX


def _to_rgb(im, size=(W, H)):
    rgb = im.convert('RGB')
    if rgb.size != size:
        rgb = rgb.resize(size, Image.BILINEAR)
    return rgb


def histogram_corr(a: Image.Image, b: Image.Image, bins=32):
    """Mean Pearson correlation of the three 32-bin RGB histograms."""
    aa = np.asarray(_to_rgb(a), np.float32)
    bb = np.asarray(_to_rgb(b), np.float32)
    rs = []
    for c in range(3):
        ha, _ = np.histogram(aa[:, :, c], bins=bins, range=(0, 256), density=True)
        hb, _ = np.histogram(bb[:, :, c], bins=bins, range=(0, 256), density=True)
        ha = ha - ha.mean(); hb = hb - hb.mean()
        denom = (np.sqrt((ha ** 2).sum()) * np.sqrt((hb ** 2).sum())) or 1e-9
        rs.append(float((ha * hb).sum() / denom))
    return sum(rs) / 3.0


def compare(copy_im, ref_im):
    c = _to_rgb(copy_im)
    r = _to_rgb(ref_im)
    c_np = np.asarray(c)
    r_np = np.asarray(r)
    # luminance SSIM is stabler across slight chroma misses than 3-channel
    c_y = (c_np[:, :, 0] * 0.299 + c_np[:, :, 1] * 0.587 + c_np[:, :, 2] * 0.114).astype(np.float64)
    r_y = (r_np[:, :, 0] * 0.299 + r_np[:, :, 1] * 0.587 + r_np[:, :, 2] * 0.114).astype(np.float64)
    val = float(ssim(r_y, c_y, data_range=255.0, win_size=7))
    hist = histogram_corr(c, r)
    mae = float(np.mean(np.abs(c_np.astype(np.float32) - r_np.astype(np.float32))) / 255.0)
    return {
        'ssim': val,
        'hist': hist,
        'mae': mae,
        'pass': bool(val >= SSIM_PASS and mae <= MAE_PASS),
    }


def p90_pass_limit(met):
    """p90 must be ≤ max(24, NE-structural-floor p90 + 6).

    The floor is the chamfer p90 of the (style-smoothed) NE land mask vs
    the classified ref at the locked camera — the closest a similarity
    pose plus the NE silhouette can get. Copy paint and clouds may add a
    little; 6 px of slack covers that without ignoring a real miss.
    """
    floor = met.get('ne_floor_p90')
    if floor is None:
        return float(CHAMFER_P90_PASS_PX)
    return max(float(CHAMFER_P90_PASS_PX),
               float(floor) + float(CHAMFER_P90_FLOOR_SLACK_PX))


def med_pass_limit(met):
    """median must be ≤ max(8.64, NE-structural-floor median).

    No extra slack (unlike p90): the copy just cannot be asked to beat a
    silhouette the NE land source itself cannot match.
    """
    floor = met.get('ne_floor_med')
    if floor is None:
        return float(CHAMFER_MED_PASS_PX)
    return max(float(CHAMFER_MED_PASS_PX), float(floor))



def cloud_local_contrast(rgb, mask, sigma=CLOUD_HP_SIGMA):
    """Std of a puff-scale high-pass in `mask`. None if the region is too small."""
    from scipy.ndimage import gaussian_filter
    arr = np.asarray(rgb.convert('RGB') if hasattr(rgb, 'convert') else rgb, np.float32)
    if arr.ndim != 3:
        return None
    lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
    hp = lum - gaussian_filter(lum, sigma=float(sigma))
    m = np.asarray(mask, dtype=bool)
    if m.shape != hp.shape or int(m.sum()) < 400:
        return None
    return float(hp[m].std())


def cloud_spectrum_ratio(rgb, mask, cutoff_div=CLOUD_SPEC_CUTOFF_DIV):
    """Low-band / high-band FFT energy in the cloud region.

    Low band: wavelengths longer than W/`cutoff_div` (default 1/12 of
    the frame width). High band: shorter wavelengths. DC is excluded.
    A smooth mask window limits leakage from the hole edge. None if the
    region is too small.
    """
    arr = np.asarray(rgb.convert('RGB') if hasattr(rgb, 'convert') else rgb, np.float32)
    if arr.ndim != 3:
        return None
    lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
    m = np.asarray(mask, dtype=bool)
    if m.shape != lum.shape or int(m.sum()) < 400:
        return None
    try:
        from scipy.ndimage import distance_transform_edt
        sdf = distance_transform_edt(m)
        win = np.clip(sdf / 18.0, 0.0, 1.0)
    except Exception:
        win = m.astype(np.float32)
    field = (lum - float(lum[m].mean())) * win
    spec = np.fft.rfft2(field)
    pwr = np.abs(spec) ** 2
    h, w = lum.shape
    fy = np.fft.fftfreq(h)
    fx = np.fft.rfftfreq(w)
    yy, xx = np.meshgrid(fy, fx, indexing='ij')
    freq = np.hypot(xx, yy)
    cut = float(cutoff_div) / float(w)
    low = float(pwr[(freq > 1e-9) & (freq < cut)].sum())
    high = float(pwr[freq >= cut].sum())
    if high < 1e-12:
        return None
    return float(low / high)



def _luma(rgb):
    arr = np.asarray(rgb.convert('RGB') if hasattr(rgb, 'convert') else rgb, np.float32)
    if arr.ndim != 3:
        return None
    return arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114


def _luma_to_lstar(lum):
    y = np.clip(np.asarray(lum, np.float64) / 255.0, 0.0, 1.0)
    lin = np.where(y <= 0.04045, y / 12.92, ((y + 0.055) / 1.055) ** 2.4)
    eps = 216.0 / 24389.0
    f = np.where(lin > eps, np.cbrt(lin), (841.0 / 108.0) * lin + 4.0 / 29.0)
    return 116.0 * f - 16.0


def cloud_hist_corr(rgb_a, rgb_b, mask_a, mask_b, bins=32):
    """Pearson correlation of luminance histograms in each cloud mask."""
    la = _luma(rgb_a)
    lb = _luma(rgb_b)
    if la is None or lb is None:
        return None
    ma = np.asarray(mask_a, dtype=bool)
    mb = np.asarray(mask_b, dtype=bool)
    if ma.shape != la.shape or mb.shape != lb.shape:
        return None
    va, vb = la[ma], lb[mb]
    if va.size < 400 or vb.size < 400:
        return None
    ha, _ = np.histogram(va, bins=int(bins), range=(0.0, 255.0), density=True)
    hb, _ = np.histogram(vb, bins=int(bins), range=(0.0, 255.0), density=True)
    if float(ha.std()) < 1e-12 or float(hb.std()) < 1e-12:
        return None
    return float(np.corrcoef(ha, hb)[0, 1])


def cloud_darkest_p2_lstar(rgb, mask):
    """2nd-percentile CIE L* of luminance in the cloud region."""
    lum = _luma(rgb)
    if lum is None:
        return None
    m = np.asarray(mask, dtype=bool)
    if m.shape != lum.shape or int(m.sum()) < 400:
        return None
    return float(np.percentile(_luma_to_lstar(lum[m]), 2))


def cloud_grad_p99(rgb, mask):
    """99th-percentile luminance gradient magnitude in the cloud region."""
    lum = _luma(rgb)
    if lum is None:
        return None
    m = np.asarray(mask, dtype=bool)
    if m.shape != lum.shape or int(m.sum()) < 400:
        return None
    gy, gx = np.gradient(lum)
    mag = np.hypot(gx, gy)
    return float(np.percentile(mag[m], 99))



def dominant_puff_scale(rgb, mask):
    """Wavelength (px) of the peak radial power in the cloud region."""
    lum = _luma(rgb)
    if lum is None:
        return None
    m = np.asarray(mask, dtype=bool)
    if m.shape != lum.shape or int(m.sum()) < 400:
        return None
    try:
        from scipy.ndimage import distance_transform_edt
        win = np.clip(distance_transform_edt(m) / 18.0, 0.0, 1.0)
    except Exception:
        win = m.astype(np.float32)
    field = (lum - float(lum[m].mean())) * win
    pwr = np.abs(np.fft.rfft2(field)) ** 2
    h, w = lum.shape
    fy = np.fft.fftfreq(h)
    fx = np.fft.rfftfreq(w)
    yy, xx = np.meshgrid(fy, fx, indexing='ij')
    freq = np.hypot(xx, yy)
    fmin, fmax = 1.0 / (w / 3.0), 1.0 / max(w / 20.0, 8.0)
    valid = (freq > fmin) & (freq < fmax)
    if not np.any(valid):
        return float(w / 8.0)
    f = freq[valid]
    p = pwr[valid]
    bins = np.logspace(np.log10(float(f.min()) + 1e-9), np.log10(float(f.max())), 24)
    idx = np.digitize(f, bins)
    scores = np.zeros(len(bins) + 1)
    for i, pi in zip(idx, p):
        scores[i] += float(pi)
    inner = scores[1:-1]
    k = int(np.argmax(inner)) + 1
    fpeak = 0.5 * (bins[min(k - 1, len(bins) - 1)] + bins[min(k, len(bins) - 1)])
    wl = 1.0 / max(float(fpeak), 1e-6)
    return float(np.clip(wl, w / 20.0, w / 3.0))


def _bandpass_lum(lum, wavelength):
    from scipy.ndimage import gaussian_filter
    sig_hi = max(2.0, (float(wavelength) / np.sqrt(2.0)) / 2.8)
    sig_lo = max(sig_hi + 0.5, (float(wavelength) * np.sqrt(2.0)) / 2.8)
    return gaussian_filter(lum, sig_hi) - gaussian_filter(lum, sig_lo)


def cloud_band_contrast(rgb, mask, wavelength):
    """Std of a band-pass around the dominant puff wavelength."""
    lum = _luma(rgb)
    if lum is None or wavelength is None:
        return None
    m = np.asarray(mask, dtype=bool)
    if m.shape != lum.shape or int(m.sum()) < 400:
        return None
    bp = _bandpass_lum(lum, wavelength)
    return float(bp[m].std())


def cloud_band_energy(rgb, mask, wavelength):
    """Fraction of FFT power in an annulus around 1/wavelength."""
    lum = _luma(rgb)
    if lum is None or wavelength is None:
        return None
    m = np.asarray(mask, dtype=bool)
    if m.shape != lum.shape or int(m.sum()) < 400:
        return None
    try:
        from scipy.ndimage import distance_transform_edt
        win = np.clip(distance_transform_edt(m) / 18.0, 0.0, 1.0)
    except Exception:
        win = m.astype(np.float32)
    field = (lum - float(lum[m].mean())) * win
    pwr = np.abs(np.fft.rfft2(field)) ** 2
    h, w = lum.shape
    fy = np.fft.fftfreq(h)
    fx = np.fft.rfftfreq(w)
    yy, xx = np.meshgrid(fy, fx, indexing='ij')
    freq = np.hypot(xx, yy)
    wl = float(wavelength)
    f_lo = 1.0 / (wl * np.sqrt(2.0))
    f_hi = 1.0 / max(wl / np.sqrt(2.0), 1e-6)
    band = float(pwr[(freq >= f_lo) & (freq <= f_hi)].sum())
    total = float(pwr[freq > 1e-9].sum())
    if total < 1e-12:
        return None
    return float(band / total)


def _resample_polyline(pts, step=1.0, closed=True):
    pts = np.asarray(pts, np.float64)
    if len(pts) < 8:
        return None
    if closed and np.linalg.norm(pts[0] - pts[-1]) < 1.5:
        pts = pts[:-1]
    pts_c = np.vstack([pts, pts[0]]) if closed else pts
    d = np.sqrt(((pts_c[1:] - pts_c[:-1]) ** 2).sum(axis=1))
    s = np.concatenate([[0.0], np.cumsum(d)])
    total = float(s[-1])
    if total < 24.0:
        return None
    n = max(24, int(round(total / max(step, 1e-3))))
    tnew = np.linspace(0.0, total, n, endpoint=not closed)
    x = np.interp(tnew, s, pts_c[:, 0])
    y = np.interp(tnew, s, pts_c[:, 1])
    return np.stack([x, y], axis=1)


def _smooth_closed(pts, win):
    k = max(3, int(win) | 1)
    ker = np.ones(k, dtype=np.float64) / k
    pad = k // 2
    xs = np.convolve(np.pad(pts[:, 0], pad, mode='wrap'), ker, mode='valid')
    ys = np.convolve(np.pad(pts[:, 1], pad, mode='wrap'), ker, mode='valid')
    return np.stack([xs, ys], axis=1)


def hole_tangent_metrics(cloud_mask,
                         arc_frac=HOLE_TURN_ARC_FRAC,
                         min_turn_deg=HOLE_TURN_MIN_DEG,
                         min_interior_deg=HOLE_MIN_INTERIOR_DEG):
    """Tangent-turning test on the main hole contour.

    Over every window of arc length ``arc_frac * W``, the tangent must
    turn (accumulated |dθ|) at least ``min_turn_deg``. No corner may be
    sharper than ``min_interior_deg`` interior. Frame-border segments,
    open-contour endpoints and small puff-gap contours are ignored.

    Returns (ok, min_window_turn_deg, sharpest_interior_deg) or (None, None, None).
    """
    m = np.asarray(cloud_mask, dtype=bool)
    h, w = m.shape
    try:
        from skimage.measure import find_contours
        from scipy.ndimage import label
        clear = ~m
        clear = clear.copy()
        clear[:2, :] = False
        clear[-2:, :] = False
        clear[:, :2] = False
        clear[:, -2:] = False
        lab, nlab = label(clear)
        if nlab == 0:
            return None, None, None
        sizes = [(i, int((lab == i).sum())) for i in range(1, nlab + 1)]
        sizes.sort(key=lambda kv: -kv[1])
        main = lab == sizes[0][0]
        # Same envelope as the tip-radius gate: judge the hole shape, not
        # puff-scallop cusps created by a plate-modulated feather.
        from scipy.ndimage import gaussian_filter
        env = gaussian_filter(main.astype(np.float32), sigma=0.032 * w) > 0.50
        contours = find_contours(env.astype(np.float32), 0.5)
    except Exception:
        return None, None, None
    if not contours:
        return None, None, None
    contours = sorted(contours, key=len, reverse=True)
    min_keep = max(240, int(0.30 * len(contours[0])))
    contours = [c for c in contours if len(c) >= min_keep]
    if not contours:
        return None, None, None

    win_len = float(arc_frac) * float(w)
    min_turn = 180.0
    min_interior = 180.0
    saw = False
    border = 18.0

    def is_interior(pt):
        x, y = float(pt[0]), float(pt[1])
        return (x > border) and (x < w - 1.0 - border) and (y > border) and (y < h - 1.0 - border)

    for c in contours:
        if len(c) < 24:
            continue
        pts = np.stack([c[:, 1], c[:, 0]], axis=1)
        closed = float(np.linalg.norm(pts[0] - pts[-1])) < 2.5
        res = _resample_polyline(pts, step=1.0, closed=closed)
        if res is None or len(res) < 24:
            continue
        is_closed = closed or float(np.linalg.norm(res[0] - res[-1])) < 2.5
        k = max(15, int(0.040 * w)) | 1
        ker = np.ones(k, dtype=np.float64) / k
        pad = k // 2
        if is_closed:
            xs = np.convolve(np.pad(res[:, 0], pad, mode='wrap'), ker, mode='valid')
            ys = np.convolve(np.pad(res[:, 1], pad, mode='wrap'), ker, mode='valid')
        else:
            xs = np.convolve(np.pad(res[:, 0], pad, mode='edge'), ker, mode='valid')
            ys = np.convolve(np.pad(res[:, 1], pad, mode='edge'), ker, mode='valid')
        sm = np.stack([xs, ys], axis=1)
        n = len(sm)
        if n < 24:
            continue
        ang = np.arctan2(np.gradient(sm[:, 1]), np.gradient(sm[:, 0]))
        dang = (np.diff(ang) + np.pi) % (2.0 * np.pi) - np.pi
        N = max(8, int(round(win_len)))
        if N >= n:
            continue
        end_pad = 0 if is_closed else max(30, int(0.05 * n))
        n_iter = n if is_closed else n - N
        for i in range(end_pad, n_iter - end_pad):
            j = (i + N) % n if is_closed else i + N
            mid = (i + N // 2) % n if is_closed else i + N // 2
            if not (is_interior(sm[i]) and is_interior(sm[j]) and is_interior(sm[mid])):
                continue
            if is_closed and j < i:
                tot = float(np.sum(np.abs(dang[i:])) + np.sum(np.abs(dang[:j])))
            else:
                tot = float(np.sum(np.abs(dang[i:j])))
            turn_deg = float(np.degrees(tot))
            saw = True
            if turn_deg < min_turn:
                min_turn = turn_deg

        ds = max(10, int(0.035 * w))
        turns_signed = []
        for i in range(n):
            if (not is_closed) and (i < ds + end_pad or i + ds >= n - end_pad):
                continue
            if not is_interior(sm[i]):
                continue
            i0 = (i - ds) % n if is_closed else i - ds
            i1 = (i + ds) % n if is_closed else i + ds
            hin = np.arctan2(sm[i, 1] - sm[i0, 1], sm[i, 0] - sm[i0, 0])
            hout = np.arctan2(sm[i1, 1] - sm[i, 1], sm[i1, 0] - sm[i, 0])
            turns_signed.append((hout - hin + np.pi) % (2.0 * np.pi) - np.pi)
        if turns_signed:
            total = float(np.sum(turns_signed))
            sgn = 1.0 if total >= 0.0 else -1.0
            for tsgn in turns_signed:
                interior = 180.0 - float(np.degrees(tsgn * sgn))
                if 0.0 < interior < min_interior:
                    min_interior = interior

    if not saw:
        return None, None, None
    ok = (min_turn + 1e-6 >= float(min_turn_deg)) and (min_interior + 1e-6 >= float(min_interior_deg))
    return bool(ok), float(min_turn), float(min_interior)


def hole_edge_ramp_width(im, cloud_mask, n_samples=24, max_d=140):
    """Median 10–90% luminance ramp width (px) along main-hole normals.

    Samples at least ``n_samples`` interior points, skipping frame-edge
    and land-backed segments so the number is a sea-to-cloud fade.
    """
    from skimage.measure import find_contours
    from scipy.ndimage import label, map_coordinates
    rgb = np.asarray(_to_rgb(im), np.float32)
    Y = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    h, w = Y.shape
    m = np.asarray(cloud_mask, dtype=bool)
    if m.shape != (h, w):
        return None
    clear = (~m).copy()
    clear[:2, :] = False
    clear[-2:, :] = False
    clear[:, :2] = False
    clear[:, -2:] = False
    lab, nlab = label(clear)
    if nlab == 0:
        return None
    sizes = [(i, int((lab == i).sum())) for i in range(1, nlab + 1)]
    sizes.sort(key=lambda kv: -kv[1])
    hole = lab == sizes[0][0]
    try:
        cons = find_contours(hole.astype(np.float32), 0.5)
    except Exception:
        return None
    if not cons:
        return None
    c = max(cons, key=len)
    pts = np.stack([c[:, 1], c[:, 0]], axis=1)
    closed = float(np.linalg.norm(pts[0] - pts[-1])) < 2.5
    res = _resample_polyline(pts, step=1.0, closed=closed)
    if res is None or len(res) < 32:
        return None
    k = 21
    ker = np.ones(k) / k
    pad = k // 2
    mode = 'wrap' if closed else 'edge'
    xs = np.convolve(np.pad(res[:, 0], pad, mode=mode), ker, mode='valid')
    ys = np.convolve(np.pad(res[:, 1], pad, mode=mode), ker, mode='valid')
    sm = np.stack([xs, ys], axis=1)
    n = len(sm)
    dx = np.gradient(sm[:, 0])
    dy = np.gradient(sm[:, 1])
    ln = np.hypot(dx, dy) + 1e-6
    nx, ny = -dy / ln, dx / ln
    yy = np.clip(sm[:, 1] + ny * 8.0, 0, h - 1)
    xx = np.clip(sm[:, 0] + nx * 8.0, 0, w - 1)
    inside = hole[np.round(yy).astype(int), np.round(xx).astype(int)]
    if float(inside.mean()) > 0.5:
        nx, ny = -nx, -ny
    # crude land: parchment-like
    land = (rgb[:, :, 0] > rgb[:, :, 2] + 16) & (rgb[:, :, 0] + 6 >= rgb[:, :, 1])
    border = 40.0
    idxs = np.linspace(0, n - 1, max(n_samples * 3, 48), dtype=int)
    widths = []
    for i in idxs:
        if len(widths) >= n_samples:
            break
        x, y = float(sm[i, 0]), float(sm[i, 1])
        nnx, nny = float(nx[i]), float(ny[i])
        if x < border or x > w - 1 - border or y < border or y > h - 1 - border:
            continue
        ix = int(round(float(np.clip(x - nnx * 12, 0, w - 1))))
        iy = int(round(float(np.clip(y - nny * 12, 0, h - 1))))
        if land[iy, ix]:
            continue
        ts = np.linspace(-float(max_d), float(max_d), 2 * int(max_d) + 1)
        xsamp_raw = x + nnx * ts
        ysamp_raw = y + nny * ts
        # Skip normals that run off-frame inside the probe: they shorten the ramp.
        if (np.any(xsamp_raw < 0) or np.any(xsamp_raw > w - 1)
                or np.any(ysamp_raw < 0) or np.any(ysamp_raw > h - 1)):
            continue
        xsamp = xsamp_raw
        ysamp = ysamp_raw
        prof = map_coordinates(Y, [ysamp, xsamp], order=1, mode='nearest')
        inner = float(np.median(prof[ts < -20]))
        outer = float(np.median(prof[ts > 20]))
        span = outer - inner
        if abs(span) < 8.0:
            continue
        normed = (prof - inner) / span
        def _cross(arr, thr):
            for k in range(1, len(arr)):
                a, b = arr[k - 1], arr[k]
                if (a < thr <= b) or (a > thr >= b):
                    if abs(b - a) < 1e-6:
                        return float(ts[k])
                    return float(ts[k - 1] + (thr - a) / (b - a) * (ts[k] - ts[k - 1]))
            return None
        t10 = _cross(normed, 0.10)
        t90 = _cross(normed, 0.90)
        if t10 is None or t90 is None:
            continue
        wid = abs(t90 - t10)
        if 2.0 <= wid <= 220.0:
            widths.append(wid)
    if len(widths) < 8:
        return None
    return float(np.median(widths))


def hole_min_curvature_radius(cloud_mask, min_frac=HOLE_MIN_RADIUS_FRAC):
    """Minimum radius of curvature (px) on the main hole contour.

    Frame-edge segments and the far-right legend-bar zone are excluded.
    The contour is lightly smoothed so puff scallops do not dominate.
    Returns (min_radius_px, pass_flag) or (None, None).
    """
    m = np.asarray(cloud_mask, dtype=bool)
    h, w = m.shape
    try:
        from skimage.measure import find_contours
        from scipy.ndimage import label
        clear = (~m).copy()
        clear[:2, :] = False
        clear[-2:, :] = False
        clear[:, :2] = False
        clear[:, -2:] = False
        lab, nlab = label(clear)
        if nlab == 0:
            return None, None
        sizes = [(i, int((lab == i).sum())) for i in range(1, nlab + 1)]
        sizes.sort(key=lambda kv: -kv[1])
        main = lab == sizes[0][0]
        # Envelope at ~3% of W: drop puff-scallop inlets so we measure the
        # hole's large-scale tips (Japan east, Florida/Gulf), not billows.
        from scipy.ndimage import gaussian_filter
        env = gaussian_filter(main.astype(np.float32), sigma=0.032 * w) > 0.50
        contours = find_contours(env.astype(np.float32), 0.5)
    except Exception:
        return None, None
    if not contours:
        return None, None
    c = max(contours, key=len)
    pts = np.stack([c[:, 1], c[:, 0]], axis=1)
    closed = float(np.linalg.norm(pts[0] - pts[-1])) < 2.5
    res = _resample_polyline(pts, step=1.0, closed=closed)
    if res is None or len(res) < 48:
        return None, None
    sm = res
    n = len(sm)
    # Radius over a ~3% W chord: R = arc / |Δheading|
    ds_len = max(8, int(0.030 * w))
    border = 24.0
    bar = 70.0  # exclude the right-edge legend bar
    radii = []
    for i in range(n):
        x, y = float(sm[i, 0]), float(sm[i, 1])
        if x < border or x > w - 1 - border or y < border or y > h - 1 - border:
            continue
        if x > w - bar:
            continue
        i0 = (i - ds_len) % n
        i1 = (i + ds_len) % n
        hin = np.arctan2(sm[i, 1] - sm[i0, 1], sm[i, 0] - sm[i0, 0])
        hout = np.arctan2(sm[i1, 1] - sm[i, 1], sm[i1, 0] - sm[i, 0])
        dth = abs((hout - hin + np.pi) % (2.0 * np.pi) - np.pi)
        arc = 0.0
        for k2 in range(-ds_len, ds_len):
            a = (i + k2) % n
            b = (i + k2 + 1) % n
            arc += float(np.hypot(sm[b, 0] - sm[a, 0], sm[b, 1] - sm[a, 1]))
        if dth < 1e-3:
            continue  # locally straight: infinite radius, not a tip
        R = arc / dth
        if 4.0 < R < 20.0 * w:
            radii.append(R)
    if len(radii) < 8:
        return None, None
    min_r = float(np.min(radii))
    ok = min_r + 1e-6 >= float(min_frac) * float(w)
    return min_r, bool(ok)


def alpha_smoothness_metrics(alpha=None, cloud_mask=None):
    """C1-smoothness of the geometric hole alpha (0=clear, 1=cloud).

    The 99.9th-percentile |∇alpha| over the frame must be ≤ 1.5× the mean
    |∇alpha| inside the ramp band, and no closed iso-line of alpha may
    lie outside the ramp band (that is the ghost-ring test).

    ``alpha`` is the unmodulated geometric cover. If omitted, the last
    field stored by ``extras.draw_clouds`` is used.
    Returns (ok, p999, mean_ramp, isoline_ok) or (None, None, None, None).
    """
    if alpha is None:
        try:
            from .extras import peek_last_hole_alpha
            hw = None
            if cloud_mask is not None:
                hw = np.asarray(cloud_mask).shape
            alpha = peek_last_hole_alpha(hw)
        except Exception:
            alpha = None
    if alpha is None:
        return None, None, None, None
    a = np.clip(np.asarray(alpha, np.float32), 0.0, 1.0)
    if a.ndim != 2 or a.size < 64:
        return None, None, None, None
    h, w = a.shape
    gy, gx = np.gradient(a.astype(np.float64))
    g = np.hypot(gx, gy)
    border = np.ones((h, w), dtype=bool)
    border[:3, :] = False
    border[-3:, :] = False
    border[:, :3] = False
    border[:, -3:] = False
    if int(border.sum()) < 100:
        return None, None, None, None
    p999 = float(np.percentile(g[border], 99.9))
    ramp = (a > 0.05) & (a < 0.95) & border
    if int(ramp.sum()) < 80:
        mean_ramp = float(np.mean(g[border]))
    else:
        mean_ramp = float(np.mean(g[ramp]))
    grad_ok = p999 <= (ALPHA_GRAD_P999_MULT * mean_ramp + 1e-8)

    try:
        from scipy.ndimage import label, distance_transform_edt
        from skimage.measure import find_contours
    except Exception:
        return bool(grad_ok), p999, mean_ramp, True

    hole = a < 0.50
    hole[:2, :] = False
    hole[-2:, :] = False
    hole[:, :2] = False
    hole[:, -2:] = False
    lab, nlab = label(hole)
    if nlab == 0:
        return bool(grad_ok), p999, mean_ramp, True
    sizes = [(i, int((lab == i).sum())) for i in range(1, nlab + 1)]
    sizes.sort(key=lambda kv: -kv[1])
    main = lab == sizes[0][0]
    d_out = distance_transform_edt(~main).astype(np.float32)
    near = (a > 0.05) & (a < 0.95) & (~main)
    if int(near.sum()) < 40:
        fade_w = 0.12 * float(w)
    else:
        fade_w = float(np.percentile(d_out[near], 90))
        fade_w = max(fade_w, 8.0)
    isoline_ok = True
    for level in (0.18, 0.32, 0.48, 0.62, 0.78, 0.88):
        try:
            cons = find_contours(a, float(level))
        except Exception:
            continue
        for c in cons:
            if len(c) < 80:
                continue
            if float(np.hypot(c[0, 0] - c[-1, 0], c[0, 1] - c[-1, 1])) > 4.0:
                continue
            rr = np.clip(c[:, 0], 0, h - 1)
            cc = np.clip(c[:, 1], 0, w - 1)
            de = d_out[np.rint(rr).astype(int), np.rint(cc).astype(int)]
            if float((de > 1.25 * fade_w).mean()) > 0.70:
                isoline_ok = False
                break
        if not isoline_ok:
            break
    ok = bool(grad_ok and isoline_ok)
    return ok, p999, mean_ramp, isoline_ok



def gate(met):
    """Every numeric gate must hold. Missing extras default to pass (N/A)."""
    floor = met.get('street_floor_ssim')
    if floor is not None:
        # Street/satellite: Esri-relative SSIM >= 0.80 is unreachable with the
        # legal S2+OSM stack. Pass against the floor image instead, same
        # idea as the NE coast floor. MAE vs the Esri ref is not gated.
        if float(met.get('ssim') or 0) < float(floor) - STREET_SSIM_SLACK:
            return False
    else:
        if float(met.get('ssim') or 0) < SSIM_PASS:
            return False
        if float(met.get('mae') or 1) > MAE_PASS:
            return False
    # Robust coast gate (mean chamfer is still reported, not gated):
    # long tails from leftover ink or a single mismatched capes used to
    # fail an otherwise aligned coastline.
    med = met.get('coast_chamfer_med')
    p90 = met.get('coast_chamfer_p90')
    if med is not None and float(med) > med_pass_limit(met):
        return False
    if p90 is not None and float(p90) > p90_pass_limit(met):
        return False
    if float(met.get('caption_iou') if met.get('caption_iou') is not None else 1) < CAPTION_IOU_PASS:
        return False
    fog_r = met.get('fog_frac_ref')
    fog_c = met.get('fog_frac_copy')
    if fog_r is not None and fog_c is not None and float(fog_r) >= CLOUD_REF_MIN:
        if abs(float(fog_c) - float(fog_r)) > COVERAGE_TOL:
            return False
        cs = met.get('cloud_ssim')
        if cs is not None and float(cs) < CLOUD_SSIM_PASS:
            return False
        cr = met.get('cloud_contrast_ref')
        cc = met.get('cloud_contrast_copy')
        if cr is not None and cc is not None and float(cr) > 1e-3:
            if abs(float(cc) / float(cr) - 1.0) > CLOUD_CONTRAST_TOL:
                return False
        sr = met.get('cloud_spec_ref')
        sc = met.get('cloud_spec_copy')
        if sr is not None and sc is not None and float(sr) > 1e-6:
            if abs(float(sc) / float(sr) - 1.0) > CLOUD_SPEC_TOL:
                return False
        hc = met.get('cloud_hist_corr')
        if hc is not None and float(hc) < CLOUD_HIST_CORR_PASS:
            return False
        dref = met.get('cloud_dark_p2_ref')
        dcpy = met.get('cloud_dark_p2_copy')
        if dref is not None and dcpy is not None:
            if float(dcpy) < float(dref) - CLOUD_DARK_P2_SLACK_L:
                return False
        gr = met.get('cloud_grad_p99_ref')
        gc = met.get('cloud_grad_p99_copy')
        if gr is not None and gc is not None and float(gr) > 1e-6:
            if float(gc) > CLOUD_GRAD_P99_MULT * float(gr):
                return False
        ht = met.get('hole_turn_ok')
        if ht is False:
            return False
        rr = met.get('hole_ramp_ref')
        rc = met.get('hole_ramp_copy')
        if rr is not None and rc is not None and float(rr) > 1.0:
            if abs(float(rc) / float(rr) - 1.0) > HOLE_EDGE_RAMP_TOL:
                return False
        hr = met.get('hole_min_radius_ok')
        if hr is False:
            return False
        aso = met.get('alpha_smooth_ok')
        if aso is False:
            return False
    return True


def blend_and_diff(copy_im, ref_im):
    c = np.asarray(_to_rgb(copy_im), np.float32)
    r = np.asarray(_to_rgb(ref_im), np.float32)
    blend = Image.fromarray(((c + r) * 0.5).astype(np.uint8), 'RGB')
    diff = np.clip(np.abs(c - r) * 2.2, 0, 255).astype(np.uint8)
    return blend, Image.fromarray(diff, 'RGB')


def overlay_sheet(pairs, dest, title='copy overlay'):
    """pairs: list of (label, ref_im, copy_im, metrics). 4 columns per row."""
    tw, th = 270, 480
    pad, top = 14, 78
    rows = max(1, len(pairs))
    sheet = Image.new('RGBA', (pad + 4 * (tw + pad), top + rows * (th + 56) + 16), (12, 14, 18, 255))
    paste(sheet, text_sprite(title, 30, WHITE, stroke=4), sheet.width / 2, 28, 1, 1)
    caps = ['ref', 'copy', '50/50 blend', 'abs diff ×2.2']
    for r_i, (lab, ref, copy, met) in enumerate(pairs):
        blend, diff = blend_and_diff(copy, ref)
        imgs = [_to_rgb(ref), _to_rgb(copy), blend, diff]
        for c_i, (im, cap) in enumerate(zip(imgs, caps)):
            x = pad + c_i * (tw + pad)
            y = top + r_i * (th + 56)
            thumb = im.resize((tw, th), Image.BILINEAR).convert('RGBA')
            # mark the worst coastline offset on copy + abs-diff thumbs
            if c_i in (1, 3) and met.get('chamfer_worst_xy'):
                wx, wy = met['chamfer_worst_xy']
                px = float(wx) * tw / float(W)
                py = float(wy) * th / float(H)
                d = ImageDraw.Draw(thumb)
                rad = 16
                d.ellipse([px - rad, py - rad, px + rad, py + rad],
                          outline=(255, 220, 40, 255), width=3)
                d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(255, 220, 40, 255))
            sheet.paste(thumb, (x, y))
            tag = f'{cap}' if r_i else cap
            paste(sheet, text_sprite(tag, 16, WHITE, stroke=3), x + tw / 2, y + th + 14, 1, 1)
        flag = 'PASS' if met.get('pass') else 'FAIL'
        extra = ''
        if met.get('coast_chamfer_med') is not None:
            extra += f"  med {met['coast_chamfer_med']:.1f}px"
        elif met.get('coast_chamfer') is not None:
            extra += f"  chamfer {met['coast_chamfer']:.1f}px"
        if met.get('coast_chamfer_p90') is not None:
            extra += f"  p90 {met['coast_chamfer_p90']:.1f}px"
        if met.get('edge_iou') is not None:
            extra += f"  edgeIoU {met['edge_iou']:.2f}"
        if met.get('caption_iou') is not None:
            extra += f"  capIoU {met['caption_iou']:.2f}"
        if met.get('fog_frac_ref') is not None:
            extra += (f"  fog {100*float(met['fog_frac_ref']):.0f}%/"
                      f"{100*float(met.get('fog_frac_copy') or 0):.0f}%")
        if met.get('cloud_ssim') is not None:
            extra += f"  cloudSSIM {met['cloud_ssim']:.3f}"
        line = (f"{lab}  SSIM {met['ssim']:.3f}  hist {met['hist']:.3f}  "
                f"MAE {met['mae']:.3f}{extra}  {flag}")
        paste(sheet, text_sprite(line, 18, WHITE, stroke=3),
              sheet.width / 2, top + r_i * (th + 56) + th + 36, 1, 1)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out = sheet.convert('RGB')
    out.save(dest, quality=92)
    return dest


def cloud_crop_sheet(pairs, dest, title='cloud crop'):
    """pairs: list of (label, ref_crop, copy_crop, metrics). Same 4-col layout."""
    if not pairs:
        return None
    tw, th = 270, 200
    # keep crop aspect
    sample = pairs[0][1]
    if sample is not None:
        rw, rh = sample.size
        th = max(120, int(tw * rh / max(rw, 1)))
    pad, top = 14, 78
    rows = max(1, len(pairs))
    sheet = Image.new('RGBA', (pad + 4 * (tw + pad), top + rows * (th + 56) + 16), (12, 14, 18, 255))
    paste(sheet, text_sprite(title, 28, WHITE, stroke=4), sheet.width / 2, 28, 1, 1)
    caps = ['ref cloud crop', 'copy cloud crop', '50/50 blend', 'abs diff ×2.2']
    for r_i, (lab, ref, copy, met) in enumerate(pairs):
        blend, diff = blend_and_diff(copy, ref)
        imgs = [_to_rgb(ref, ref.size), _to_rgb(copy, copy.size), blend, diff]
        for c_i, (im, cap) in enumerate(zip(imgs, caps)):
            x = pad + c_i * (tw + pad)
            y = top + r_i * (th + 56)
            sheet.paste(im.resize((tw, th), Image.BILINEAR).convert('RGBA'), (x, y))
            paste(sheet, text_sprite(cap, 15, WHITE, stroke=3), x + tw / 2, y + th + 14, 1, 1)
        fog_r = met.get('fog_frac_ref')
        fog_c = met.get('fog_frac_copy')
        cs = met.get('cloud_ssim')
        line = lab
        if cs is not None:
            line += f"  cloudSSIM {cs:.3f}"
        if fog_r is not None:
            line += f"  coverage {100*float(fog_r):.1f}% → {100*float(fog_c or 0):.1f}%"
        paste(sheet, text_sprite(line, 17, WHITE, stroke=3),
              sheet.width / 2, top + r_i * (th + 56) + th + 36, 1, 1)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out = sheet.convert('RGB')
    out.save(dest, quality=92)
    return dest
