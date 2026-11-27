"""Perspective camera looking at the mercator map plane (tilted 2.5D map).

Used for the 6yqQ t12 Pacific-to-Antarctica shot: a receding map with a
straight northern sheet edge and a blue grid beyond it — not a sphere.
Legal imagery is the same NASA BM + Natural Earth bathymetry mercator.
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageDraw

from .core import W, H, MERC_W, MERC_SIZE, wx, wy, lat_of


def _basis(cam):
    lon0, lat0 = float(cam.lon), float(cam.lat)
    Xc, Yc = wx(lon0), wy(lat0)
    tilt = math.radians(float(getattr(cam, 'tilt', 0) or 0))
    azi = math.radians(float(getattr(cam, 'azi', 0) or 0))
    alt = getattr(cam, 'alt', None)
    if alt is None:
        fov = math.radians(max(8.0, float(getattr(cam, 'fov', 50) or 50)))
        # Nadir-equivalent altitude so the centre row spans ~hd degrees of lat.
        alt = float(cam.k) * H / (2.0 * math.tan(fov / 2.0))
    alt = float(alt)
    ex = Xc + alt * math.sin(tilt) * math.sin(azi)
    ey = Yc - alt * math.sin(tilt) * math.cos(azi)
    ez = alt * math.cos(tilt)
    eye = np.array([ex, ey, ez], dtype=np.float64)
    look = np.array([Xc, Yc, 0.0], dtype=np.float64)
    fwd = look - eye
    n = np.linalg.norm(fwd)
    fwd = fwd / max(n, 1e-9)
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(fwd, world_up)
    rn = np.linalg.norm(right)
    if rn < 1e-8:
        right = np.array([1.0, 0.0, 0.0])
    else:
        right = right / rn
    up = np.cross(right, fwd)
    up = up / max(np.linalg.norm(up), 1e-9)
    return eye, fwd, right, up, float(alt)


def _fov_terms(cam):
    fov = math.radians(max(8.0, float(getattr(cam, 'fov', 50) or 50)))
    th = math.tan(fov / 2.0)
    tw = th * (W / float(H))
    cx = W / 2.0 if getattr(cam, 'cx', None) is None else float(cam.cx)
    cy = H / 2.0 if getattr(cam, 'cy', None) is None else float(cam.cy)
    return th, tw, cx, cy


def invert_grid(h, w, cam):
    """lon, lat, valid, mx, my for a (h,w) screen grid."""
    eye, fwd, right, up, _alt = _basis(cam)
    th, tw, cx, cy = _fov_terms(cam)
    sx = (np.arange(w) + 0.5) * (W / w)
    sy = (np.arange(h) + 0.5) * (H / h)
    XX, YY = np.meshgrid(sx, sy)
    cam_x = (XX - cx) / (W / 2.0) * tw
    cam_y = (YY - cy) / (H / 2.0) * th
    dirs = (fwd[None, None, :]
            + right[None, None, :] * cam_x[:, :, None]
            + up[None, None, :] * cam_y[:, :, None])
    dz = dirs[:, :, 2]
    valid = dz < -1e-8
    t = np.where(valid, -eye[2] / dz, np.nan)
    valid = valid & (t > 0)
    mx = eye[0] + t * dirs[:, :, 0]
    my = eye[1] + t * dirs[:, :, 1]
    lon = np.where(valid, (mx / float(MERC_SIZE.get()) * 360.0 - 180.0 + 180.0) % 360.0 - 180.0, 0.0)
    # lat_of on a clipped mercator y
    yclip = np.clip(my, 1e-6, float(MERC_SIZE.get()) - 1e-6)
    # vectorized mercator inverse
    lat = np.degrees(np.arctan(np.sinh(np.pi * (1.0 - 2.0 * yclip / float(MERC_SIZE.get())))))
    lat = np.where(valid, lat, 0.0)
    return lon, lat, valid, mx, my


def forward(lon, lat, cam):
    """Project a lon/lat through the tilted camera to screen (x, y)."""
    eye, fwd, right, up, _alt = _basis(cam)
    th, tw, cx, cy = _fov_terms(cam)
    # Wrap mercator X to the camera's sheet so a Pacific meridian keeps
    # Alaska to the right of Kamchatka instead of a 360° jump left.
    mx = wx(float(lon))
    mw = float(MERC_SIZE.get())
    x0 = float(eye[0])
    dx = (mx - x0 + mw / 2.0) % mw - mw / 2.0
    P = np.array([x0 + dx, wy(float(lat)), 0.0], dtype=np.float64)
    v = P - eye
    z = float(np.dot(v, fwd))
    if z <= 1e-8:
        return -1e6, -1e6
    x_cam = float(np.dot(v, right)) / z
    y_cam = float(np.dot(v, up)) / z
    x = cx + (x_cam / tw) * (W / 2.0)
    y = cy + (y_cam / th) * (H / 2.0)
    return x, y


def _blue_grid(h, w, step=70, col=(28, 92, 210)):
    im = Image.new('RGB', (w, h), (14, 58, 168))
    d = ImageDraw.Draw(im)
    # scale grid to frame
    sx = w / float(W)
    sy = h / float(H)
    st = max(12, int(round(step * min(sx, sy))))
    c = tuple(col)
    for x in range(0, w + 1, st):
        d.line([(x, 0), (x, h)], fill=c, width=max(1, int(2 * sx)))
    for y in range(0, h + 1, st):
        d.line([(0, y), (w, y)], fill=c, width=max(1, int(2 * sy)))
    return np.asarray(im)


def render_plate(merc, cam, out_hw=None):
    """RGB plate of the mercator sampled through the tilted camera.

    Rays that miss the plane, leave the mercator, or pass a northern sheet
    clip become the blue studio grid seen above the t12 map edge.
    """
    hs, ws = out_hw or (H, W)
    lon, lat, valid, mx, my = invert_grid(hs, ws, cam)
    mw, mh = merc.size
    arr = np.asarray(merc)
    # sample mercator (periodic in x)
    xi = np.floor(np.mod(mx, float(mw))).astype(np.int32)
    yi = np.round(my).astype(np.int32)
    in_map = valid & (yi >= 0) & (yi < mh)
    # optional northern clip (straight sheet edge). Grid is ONLY used for
    # the sky / north-of-sheet region (t12), never below Antarctica.
    nclip = getattr(cam, 'north_clip_lat', None)
    north_grid = np.zeros(valid.shape, dtype=bool)
    if nclip is not None:
        north_grid = valid & (lat > float(nclip))
        in_map = in_map & (lat <= float(nclip))
    north_grid = north_grid | (valid & (yi < 0))
    # invalid rays in the upper third are sky; lower misses stay on ice.
    yy = (np.arange(hs) + 0.5) * (H / hs)
    upper = yy[:, None] < (H * 0.42)
    use_grid = north_grid | ((~valid) & upper)
    xi = np.clip(xi, 0, mw - 1)
    yi_c = np.clip(yi, 0, mh - 1)
    rgb = arr[yi_c, xi]
    grid = _blue_grid(hs, ws)
    # South of the mercator sheet: continue Antarctica by reflecting the
    # last ice rows so the texture runs to the frame edge with no seam.
    south = valid & (yi >= mh) & ~use_grid
    out = np.where(in_map[:, :, None], rgb, np.where(use_grid[:, :, None], grid, rgb))
    if south.any():
        # Continue Antarctica by resampling the visible ice band: each new
        # row is a horizontally rolled ice row, then blurred more with
        # distance. That keeps grain and colour without a mirrored coast
        # or a flat grey bar.
        from scipy.ndimage import gaussian_filter
        hs, ws = south.shape
        ys = np.where(in_map.any(axis=1))[0]
        if len(ys):
            y_last = int(ys.max())
            y0 = max(0, y_last - 80)
            band = out[y0:y_last + 1].astype(np.float32)
            hband = band.shape[0]
            ext = out.astype(np.float32).copy()
            yy = np.arange(hs)
            over = yy - y_last
            south_rows = np.where(over > 0)[0]
            if len(south_rows):
                # vectorized row pick + roll
                k = over[south_rows]
                src_i = (hband - 1 - (k * 3) % max(hband - 1, 1)).astype(np.int32)
                src_i = np.clip(src_i, 0, hband - 1)
                # smooth-ish per-row x shift
                shifts = np.mod((np.sin(k / 19.0) * 90 + k * 0.85).astype(np.int32), ws)
                rows = band[src_i]  # (n, ws, 3)
                # apply per-row roll
                xidx = (np.arange(ws)[None, :] - shifts[:, None]) % ws
                ext[south_rows] = np.take_along_axis(rows, xidx[:, :, None], axis=1)
            # blur grows with distance from the edge
            # apply two blurs and lerp by distance
            mild = gaussian_filter(ext, sigma=(2.0, 3.0, 0.0))
            heavy = gaussian_filter(ext, sigma=(7.0, 10.0, 0.0))
            dist = np.clip(over.astype(np.float32) / 70.0, 0, 1)[:, None]
            ext = mild * (1.0 - dist)[:, :, None] + heavy * dist[:, :, None]
            # long dissolve from a little above the edge
            fade_y = np.clip((yy.astype(np.float32) - (y_last - 12)) / 28.0, 0, 1)
            fade_y = fade_y * fade_y * (3 - 2 * fade_y)
            take = south | ((yy[:, None] >= max(0, y_last - 12)) & in_map)
            mixed = (out.astype(np.float32) * (1.0 - fade_y)[:, None, None]
                     + ext * fade_y[:, None, None])
            out = out.astype(np.float32)
            out[take] = mixed[take]
            out = np.clip(out, 0, 255).astype(np.uint8)
    return Image.fromarray(out.astype(np.uint8), 'RGB')
