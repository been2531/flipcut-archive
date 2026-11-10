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
  cloud-region local-contrast (std of a high-pass) within +/- 15% of the ref
  cloud-region radial power-spectrum (low/high band energy) within +/- 20% of the ref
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
CLOUD_CONTRAST_TOL = 0.15  # |copy/ref - 1| of high-pass std in the cloud region
CLOUD_HP_SIGMA = 14.0      # puff-scale high-pass at full resolution
CLOUD_SPEC_TOL = 0.20      # |copy/ref - 1| of low/high-band energy ratio
CLOUD_SPEC_CUTOFF_DIV = 12.0  # low band = wavelengths longer than W/12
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
