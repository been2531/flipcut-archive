"""Sphere ray-tracer: equirectangular texture sampling with AA, lighting and atmosphere.

Everything is evaluated in horizontal strips so that peak memory stays small enough for a
1.5 GB container while a 1080x1920 frame is traced.
"""
from __future__ import annotations

import numpy as np
from PIL import Image


def latlon_to_vec(lat_deg, lon_deg):
    lat = np.radians(np.asarray(lat_deg, dtype=np.float64))
    lon = np.radians(np.asarray(lon_deg, dtype=np.float64))
    return np.stack([np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)], axis=-1)


def mask_bilinear(mask: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Bilinear sample of an equirectangular mask at (lat, lon). Accepts HxW or HxWxC."""
    h, w = mask.shape[:2]
    x = (lon + 180.0) / 360.0 * w
    y = (90.0 - lat) / 180.0 * h
    x = np.mod(x, w)
    y = np.clip(y, 0.0, h - 1.001)
    x0 = x.astype(np.int32)
    y0 = y.astype(np.int32)
    fx = (x - x0).astype(np.float32)
    fy = (y - y0).astype(np.float32)
    x1 = (x0 + 1) % w
    y1 = np.minimum(y0 + 1, h - 1)
    if mask.ndim == 3:
        fx = fx[..., None]
        fy = fy[..., None]
    c00 = mask[y0, x0].astype(np.float32)
    c01 = mask[y0, x1].astype(np.float32)
    c10 = mask[y1, x0].astype(np.float32)
    c11 = mask[y1, x1].astype(np.float32)
    top = c00 + (c01 - c00) * fx
    bot = c10 + (c11 - c10) * fx
    return (top + (bot - top) * fy) * (1.0 / 255.0)


class Texture:
    """Equirectangular RGB texture with a half-resolution mip level."""
    def __init__(self, path: str, max_width: int = 8192):
        im = Image.open(path).convert("RGB")
        if im.width > max_width:
            im = im.resize((max_width, max_width // 2), Image.LANCZOS)
        self.base = np.asarray(im, dtype=np.uint8)
        im2 = Image.fromarray(self.base).resize((self.base.shape[1] // 2, self.base.shape[0] // 2), Image.BILINEAR)
        self.mip = np.asarray(im2, dtype=np.uint8)
        self.h, self.w = self.base.shape[:2]

    @staticmethod
    def _bilinear(tex: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
        h, w = tex.shape[:2]
        x = np.mod(u, w)
        y = np.clip(v, 0.0, h - 1.001)
        x0 = x.astype(np.int32)
        y0 = y.astype(np.int32)
        fx = (x - x0).astype(np.float32)[..., None]
        fy = (y - y0).astype(np.float32)[..., None]
        x1 = x0 + 1
        x1[x1 >= w] = 0
        y1 = np.minimum(y0 + 1, h - 1)
        flat = tex.reshape(-1, 3)
        b0 = (y0 * w).astype(np.int32)
        b1 = (y1 * w).astype(np.int32)
        i00 = b0 + x0
        c = flat[i00].astype(np.float32)
        d = flat[b0 + x1].astype(np.float32)
        d -= c
        d *= fx
        c += d
        d2 = flat[b1 + x0].astype(np.float32)
        e = flat[b1 + x1].astype(np.float32)
        e -= d2
        e *= fx
        d2 += e
        d2 -= c
        d2 *= fy
        c += d2
        c *= np.float32(1.0 / 255.0)
        return c

    def sample(self, lat: np.ndarray, lon: np.ndarray, blur: np.ndarray | None = None,
               bbox=None) -> np.ndarray:
        if bbox is None:
            u = (lon + 180.0) / 360.0 * self.w
            v = (90.0 - lat) / 180.0 * self.h
        else:
            lon0, lat0, lon1, lat1 = bbox
            u = (lon - lon0) / (lon1 - lon0) * self.w
            v = (lat1 - lat) / (lat1 - lat0) * self.h
        col = self._bilinear(self.base, u, v)
        if blur is not None:
            m = blur > 0.02
            if m.any():
                sub_u = u[m]
                sub_v = v[m]
                cols = self._bilinear(self.mip, sub_u * 0.5, sub_v * 0.5)
                wgt = blur[m][:, None]
                col[m] = col[m] * (1.0 - wgt) + cols * wgt
        return col


class Camera:
    """Perspective camera that frames the sphere centred on a (lat, lon) direction."""

    def __init__(self, width: int, height: int, fov_deg: float = 40.0):
        self.w, self.h = width, height
        self.aspect = width / height
        self.fov = fov_deg
        self._px = ((np.arange(width, dtype=np.float32) + 0.5) / width * 2.0 - 1.0)
        self._py = ((np.arange(height, dtype=np.float32) + 0.5) / height * 2.0 - 1.0)

    def basis(self, lat: float, lon: float, dist: float, roll: float = 0.0):
        pos = latlon_to_vec(lat, lon) * dist
        fwd = -pos / np.linalg.norm(pos)
        up_ref = np.array([0.0, 1.0, 0.0])
        right = np.cross(up_ref, fwd)
        if np.linalg.norm(right) < 1e-6:
            right = np.array([1.0, 0.0, 0.0])
        right /= np.linalg.norm(right)
        up = np.cross(fwd, right)
        if roll:
            c, s = np.cos(roll), np.sin(roll)
            right, up = right * c - up * s, right * s + up * c
        return (pos.astype(np.float32), fwd.astype(np.float32),
                right.astype(np.float32), up.astype(np.float32))

    def project(self, lat, lon, cam, shift=(0.0, 0.0)):
        """Project lon/lat points to pixel coordinates -> (x, y, visible)."""
        pos, fwd, right, up = cam
        p = np.atleast_2d(latlon_to_vec(lat, lon))
        rel = p - pos[None, :]
        z = rel @ fwd
        x = rel @ right
        y = rel @ up
        t = np.tan(np.radians(self.fov) / 2.0)
        valid = z > 1e-6
        zs = np.where(valid, z, 1.0)
        sx = (x / zs) / (t * self.aspect)
        sy = (y / zs) / t
        px = (sx + shift[0] + 1.0) * 0.5 * self.w
        py = (1.0 - (sy + shift[1])) * 0.5 * self.h
        facing = ((pos - p) * p).sum(axis=1) > 0
        return px, py, valid & facing


def render_globe(tex: Texture, cam: Camera, cam_state, sun_dir, shift=(0.0, 0.0),
                 atmosphere: float = 1.0, strips: int = 8, masks=None, detail=None):
    """Trace the sphere.

    masks  : {arr: (H, W, 4) uint8 packed fill layer (rgb = tint, a = weight), alpha: float}
    detail : {tex: Texture, bbox: [lon0, lat0, lon1, lat1], blend: float} high-resolution patch
             that replaces the base texture inside its bounding box.
    """
    fill_info = masks
    pos, fwd, right, up = cam_state
    W, H = cam.w, cam.h
    t = np.tan(np.radians(cam.fov) / 2.0)
    sun = np.asarray(sun_dir, dtype=np.float32)

    col = np.zeros((W, H, 3), dtype=np.float32)
    alpha = np.zeros((W, H), dtype=np.float32)
    rho = np.full((W, H), 9.0, dtype=np.float32)

    dist2 = float(pos @ pos)
    Cc = dist2 - 1.0
    R = 1.0 / np.sqrt(max(dist2 - 1.0, 1e-6))

    xs = (cam._px - shift[0]) * (t * cam.aspect)
    ys = (cam._py - shift[1]) * t
    rr_full = np.sqrt(xs[:, None] ** 2 + ys[None, :] ** 2)
    feather = 1.5 * (2.0 * t / H)

    band = int(np.ceil(H / strips))
    for s in range(strips):
        y0, y1 = s * band, min(H, (s + 1) * band)
        if y0 >= y1:
            continue
        rr = rr_full[:, y0:y1]
        # strips fully outside the disc are pure background
        if float(rr.min()) > R + 3 * feather:
            rho[:, y0:y1] = rr
            continue

        ysv = ys[y0:y1][None, :]
        dx = fwd[0] + xs[:, None] * right[0] + ysv * up[0]
        dy = fwd[1] + xs[:, None] * right[1] + ysv * up[1]
        dz = fwd[2] + xs[:, None] * right[2] + ysv * up[2]

        A = dx * dx + dy * dy
        A += dz * dz
        B = 2.0 * (pos[0] * dx + pos[1] * dy)
        B += 2.0 * pos[2] * dz
        disc = B * B - 4.0 * A * Cc
        np.subtract(disc, 0.0, out=disc)
        hit = disc > 0.0
        if not hit.any():
            rho[:, y0:y1] = rr
            continue
        sq = np.sqrt(np.maximum(disc, 0.0))
        tt = (-B - sq) / (2.0 * A)
        np.multiply(tt, 1.0, out=tt)

        pxw = pos[0] + tt * dx
        pyw = pos[1] + tt * dy
        pzw = pos[2] + tt * dz
        inv = np.sqrt(pxw * pxw + pyw * pyw + pzw * pzw)
        inv_on = 1.0 / np.maximum(inv, np.float32(1e-9))
        nx = pxw * inv_on
        ny = pyw * inv_on
        nz = pzw * inv_on

        lat = np.degrees(np.arcsin(np.clip(ny, -1.0, 1.0)))
        lon = np.degrees(np.arctan2(nz, nx))

        invA = 1.0 / np.sqrt(A)
        vx = -dx * invA
        vy = -dy * invA
        vz = -dz * invA
        ndv = np.abs(nx * vx + ny * vy)
        ndv += nz * vz
        ndv = np.abs(ndv)
        blur = np.clip(ndv * -3.0 + 2.9, 0.0, 1.0)

        c = None
        if detail is not None:
            lon0, lat0, lon1, lat1 = detail["bbox"]
            bl = max(1e-3, float(detail.get("blend", 1.0)))
            w = np.clip((lon - lon0) / bl, 0.0, 1.0) * np.clip((lon1 - lon) / bl, 0.0, 1.0)
            w *= np.clip((lat - lat0) / bl, 0.0, 1.0) * np.clip((lat1 - lat) / bl, 0.0, 1.0)
            wmin, wmax = float(w.min()), float(w.max())
        else:
            wmin = wmax = 0.0

        if detail is not None and wmin > 0.999:
            c = detail["tex"].sample(lat, lon, bbox=detail["bbox"])
        else:
            c = tex.sample(lat, lon, blur)
            if detail is not None and wmax > 0.001:
                m = w > 0.001
                sub = detail["tex"].sample(lat[m], lon[m], bbox=detail["bbox"])
                wm = w[m][:, None]
                c[m] = c[m] * (1.0 - wm) + sub * wm

        fill = fill_info
        if fill is not None:
            pk = mask_bilinear(fill["arr"], lat, lon)
            wgt = np.clip(pk[..., 3] * float(fill["alpha"]), 0.0, 1.0)
            if float(wgt.max()) > 0.002:
                wm = wgt[..., None]
                c = c * (1.0 - wm) + pk[..., :3] * wm

        ndl = nx * sun[0] + ny * sun[1]
        ndl += nz * sun[2]
        diff = np.clip(ndl, 0.0, 1.0)
        shade = np.power(diff, 0.85) * 0.95 + 0.30
        c *= shade[..., None]

        twilight = np.exp(-(ndl * ndl) / 0.02) * 0.18
        c[..., 0] += twilight * 0.5
        c[..., 1] += twilight * 0.25

        rim = np.power(np.clip(1.0 - ndv, 0.0, 1.0), 2.2) * atmosphere
        c[..., 2] += rim * 1.15
        c[..., 1] += rim * 0.45
        c[..., 0] += rim * 0.18

        a = np.clip((R - rr) / feather + 0.5, 0.0, 1.0)
        a *= hit
        col[:, y0:y1] = c
        alpha[:, y0:y1] = a
        rho[:, y0:y1] = rr
        del dx, dy, dz, A, B, disc, hit, sq, tt, pxw, pyw, pzw, inv, nx, ny, nz, c, a
    return col, alpha, rho, R


def space_background(w: int, h: int, rng: np.random.Generator, nebula: bool = True) -> np.ndarray:
    """Starfield over a deep-space gradient. Returns float32 (W,H,3)."""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    base = np.zeros((w, h, 3), dtype=np.float32)
    base[..., 0] = (0.010 + 0.018 * yy.T)
    base[..., 1] = (0.013 + 0.022 * yy.T)
    base[..., 2] = (0.026 + 0.048 * yy.T)

    if nebula:
        n = rng.random((26, 44)).astype(np.float32)
        neb = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                         dtype=np.float32).T / 255.0
        neb = np.clip((neb - 0.45) * 2.0, 0.0, 1.0) ** 2
        base[..., 0] += neb * 0.022
        base[..., 1] += neb * 0.014
        base[..., 2] += neb * 0.040

    n_stars = int(w * h / 700)
    xs = rng.integers(0, w, n_stars)
    ys = rng.integers(0, h, n_stars)
    mag = rng.random(n_stars) ** 3.0
    tint = rng.random(n_stars)
    for i in range(n_stars):
        b = 0.30 + 0.95 * mag[i]
        col = np.array([b * (0.82 + 0.3 * tint[i]), b * 0.92, b * (1.08 - 0.25 * tint[i])], dtype=np.float32)
        x, y = int(xs[i]), int(ys[i])
        base[x, y] = np.maximum(base[x, y], col)
        if mag[i] > 0.5:
            k = np.float32(0.30 + 0.3 * mag[i])
            for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                x2, y2 = (x + ddx) % w, (y + ddy) % h
                base[x2, y2] = np.maximum(base[x2, y2], col * k)
    return base
