"""Screen-space anti-aliased vector border renderer (zero raster LOD shimmer).

Renders Chaikin-smoothed country borders directly in screen space on a supersampled
subpixel mask per frame, then composites once so shared borders never double-darken and
zoom/pan transitions remain temporally rock-solid.

Ink and width come from the reference measurement, not from taste: ``geoglobetales_presets.json``
carries, per playlist, the border the reference corpus actually draws — ``modern_geo``
``overlays.modern_borders`` is ``{"style": "solid hairline", "rgba": [214, 226, 238, 90],
"width_px": 1.1}`` measured on the 720p reference frames. A 1.1 px line at 35 % alpha is a
*faint* ridge; a hard-drawn 2.4 px casing under a 1.15 px 66 % hairline read as a heavy
contrast stroke, which is both further from the reference look and the least temporally stable
thing on screen: a one-pixel ridge changes brightness by its whole amplitude when the camera
moves a fraction of a pixel, and motion_strip's border_flicker measures exactly that.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np

W, H = 1080, 1920
VECTOR_BORDER_OUTER_PX_1080 = 2.4      # legacy dark casing; drawn only when a style has a shadow
VECTOR_BORDER_INNER_PX_1080 = 1.15
REF_FRAME_H = 720.0                    # preset frames were measured on 720 x 1280 shorts
HERE = Path(__file__).resolve().parent
PRESETS_PATH = HERE / "geoglobetales_presets.json"

# Measured fallbacks (geoglobetales_presets.json -> playlists.<pl>...map_plate.overlays).
DEFAULT_BORDER_STYLE = {
    "playlist": "modern_geo",
    "hair_px_720": 1.1,
    "hair_rgba": (214, 226, 238, 90),
    "shadow_px_720": 0.0,
    "shadow_rgba": (0, 0, 0, 0),
    "shadow_offset_px_720": 0.0,
    "source": "measured fallback (modern_geo overlays.modern_borders)",
}


def reference_border_style(playlist: str | None = None, presets_path: Path | None = None) -> dict:
    """The measured border ink for a playlist (values stay in the preset's 720p units).

    ``modern_geo`` names the layer ``modern_borders``; the historical playlists name it
    ``borders``. Anything unreadable falls back to the literal measured default, so a missing
    preset can never turn into a hand-picked width.
    """
    style = dict(DEFAULT_BORDER_STYLE)
    path = Path(presets_path or PRESETS_PATH)
    try:
        presets = json.loads(path.read_text(encoding="utf-8"))
        pls = presets.get("playlists") or {}
        pl = pls.get(playlist or "modern_geo") or pls.get("modern_geo") or {}
        ov = ((pl.get("visual_and_geo_from_playlist_presets") or {}).get("map_plate") or {}).get("overlays") or {}
        b = ov.get("modern_borders") or ov.get("borders")
        if b:
            style["playlist"] = playlist or "modern_geo"
            if b.get("width_px") is not None:
                style["hair_px_720"] = float(b["width_px"])
            rgba = b.get("rgba") or b.get("light_rgba")
            if rgba and len(rgba) == 4:
                style["hair_rgba"] = tuple(int(v) for v in rgba)
            shadow = b.get("under_shadow") or b.get("dark_rgba")
            if shadow and len(shadow) == 4:
                style["shadow_px_720"] = float(b.get("width_px") or style["hair_px_720"])
                style["shadow_rgba"] = tuple(int(v) for v in shadow)
                style["shadow_offset_px_720"] = float(b.get("dark_offset_px") or 1.0)
            style["source"] = f"presets:{style['playlist']}"
    except Exception:  # a preset read must never stop a render; the measured default stands
        pass
    return style


def lat_to_merc_y(lat: float) -> float:
    lat = max(-85.0511, min(85.0511, float(lat)))
    s = math.sin(math.radians(lat))
    return 0.5 - math.log((1.0 + s) / (1.0 - s)) / (4.0 * math.pi)


class VectorBorderLayer:
    """Pre-projected Mercator country border rings with fast frustum culling."""

    def __init__(self, geojson_paths: list[Path], playlist: str | None = None,
                 style: dict | None = None):
        self.style = dict(style) if style else reference_border_style(playlist)
        by_name: dict[str, list[dict]] = {}
        # Load coarser paths first, finer paths overwrite by country name
        for gp in geojson_paths:
            gp = Path(gp)
            if not gp.is_file():
                continue
            gj = json.loads(gp.read_text(encoding="utf-8"))
            for feat in gj.get("features", []):
                nm = feat.get("properties", {}).get("name") or f"anon_{len(by_name)}"
                geom = feat.get("geometry") or {}
                gtype = geom.get("type")
                coords = geom.get("coordinates") or []
                # Line features (MultiLineString) are open border runs produced by clipping a
                # country to a plate bbox; they must be drawn open, not closed.
                closed = gtype in ("Polygon", "MultiPolygon")
                if gtype == "Polygon":
                    polys = [coords]
                elif gtype == "MultiPolygon":
                    polys = coords
                elif gtype == "MultiLineString":
                    polys = [[ln] for ln in coords]
                elif gtype == "LineString":
                    polys = [[coords]]
                else:
                    polys = []
                rings: list[dict] = []
                for poly in polys:
                    for ring in poly:
                        if len(ring) < 3:
                            continue
                        arr = np.asarray(ring, dtype=np.float64)
                        mx = (arr[:, 0] + 180.0) / 360.0
                        # Vectorized Mercator Y
                        lats = np.clip(arr[:, 1], -85.0511, 85.0511)
                        s = np.sin(np.radians(lats))
                        my = 0.5 - np.log((1.0 + s) / (1.0 - s)) / (4.0 * math.pi)
                        mxy = np.column_stack([mx, my])
                        rings.append({
                            "mxy": mxy, "closed": closed,
                            "bbox": (float(mx.min()), float(my.min()), float(mx.max()), float(my.max())),
                        })
                if rings:
                    by_name[nm] = rings
        self.rings: list[dict] = [r for rs in by_name.values() for r in rs]

    def render(
        self,
        frame_bgr: np.ndarray,
        cam_lon: float,
        cam_lat: float,
        span_lon_deg: float,
        hair_px: float | None = None,
        hair_rgba: tuple[int, int, int, int] | None = None,
        shadow_px: float | None = None,
        shadow_rgba: tuple[int, int, int, int] | None = None,
        shadow_offset_px: float | None = None,
        supersample: int = 2,
        soft_px: float = 0.0,
    ) -> np.ndarray:
        """Draw the measured hairline (and its under-shadow, when the preset has one).

        ``hair_px`` is in *render* pixels; the caller passes the preset's 720p value scaled to
        the frame height. Everything else comes from ``self.style`` (the reference measurement).
        """
        if not self.rings:
            return frame_bgr
        st = self.style
        h, w = frame_bgr.shape[:2]
        scale = float(h) / REF_FRAME_H
        hp = float(hair_px if hair_px is not None else st["hair_px_720"] * scale)
        hr = tuple(hair_rgba or st["hair_rgba"])
        sp = float(shadow_px if shadow_px is not None else st.get("shadow_px_720", 0.0) * scale)
        sr = tuple(shadow_rgba or st.get("shadow_rgba", (0, 0, 0, 0)))
        soff = float(shadow_offset_px if shadow_offset_px is not None
                     else st.get("shadow_offset_px_720", 0.0) * scale)
        cx = (cam_lon + 180.0) / 360.0
        cy = lat_to_merc_y(cam_lat)
        s_norm = w / max(1e-6, span_lon_deg / 360.0)
        half_mx = (w * 0.5) / s_norm + 0.01
        half_my = (h * 0.5) / s_norm + 0.01
        vx0, vx1 = cx - half_mx, cx + half_mx
        vy0, vy1 = cy - half_my, cy + half_my

        shift = 4
        mul = supersample * (1 << shift)
        ox = w * 0.5 * mul
        oy = h * 0.5 * mul
        scale_fp = s_norm * mul

        m_line = np.zeros((h * supersample, w * supersample), dtype=np.uint8)
        m_shadow = (np.zeros_like(m_line) if (sp > 0 and sr[3] > 0) else None)
        t_line = max(1, int(round(hp * supersample)))
        t_shadow = max(1, int(round(sp * supersample)))
        sh_off = np.round(soff * supersample * (1 << shift))

        drawn = 0
        for r in self.rings:
            rx0, ry0, rx1, ry1 = r["bbox"]
            if ry1 < vy0 or ry0 > vy1:
                continue
            # Handle optional longitudinal wrap (-1, 0, +1)
            for wrap in (-1.0, 0.0, 1.0):
                if rx1 + wrap < vx0 or rx0 + wrap > vx1:
                    continue
                mxy = r["mxy"]
                px = ((mxy[:, 0] + wrap - cx) * scale_fp + ox)
                py = ((mxy[:, 1] - cy) * scale_fp + oy)
                pts = np.round(np.column_stack([px, py])).astype(np.int32).reshape((-1, 1, 2))
                is_closed = bool(r.get("closed", True))
                cv2.polylines(m_line, [pts], isClosed=is_closed, color=255, thickness=t_line,
                              lineType=cv2.LINE_AA, shift=shift)
                if m_shadow is not None:
                    pts_sh = (pts + sh_off).astype(np.int32)
                    cv2.polylines(m_shadow, [pts_sh], isClosed=is_closed, color=255,
                                  thickness=t_shadow, lineType=cv2.LINE_AA, shift=shift)
                drawn += 1

        if drawn == 0:
            return frame_bgr

        def _coverage(mask: np.ndarray) -> np.ndarray:
            # A hairlines' coverage is quantised by the supersample grid; one extra low-pass at
            # sub-pixel scale removes the last step between frames and keeps a 1.6 px stroke's
            # peak where it was (the filter is normalised, not attenuating).
            if soft_px > 0 and supersample > 1:
                k = max(3, int(round(soft_px * supersample * 2)) | 1)
                mask = cv2.GaussianBlur(mask, (k, k), soft_px * supersample * 0.5)
            # Box-filter the supersampled coverage down to the frame: every pixel carries the
            # fraction of its own area the stroke covers, which is what makes a moving hairline
            # keep its brightness between frames instead of stepping between 0 and 1.
            if supersample > 1:
                return cv2.resize(mask, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
            return (mask.astype(np.float32) / 255.0)

        a_line = _coverage(m_line)
        a_shadow = _coverage(m_shadow) if m_shadow is not None else None

        # Smooth opacity fade at continent scale so dense interior borders stay calm
        fade_u = max(0.0, min(1.0, (span_lon_deg - 28.0) / 54.0))
        zoom_fade = 1.0 - 0.40 * fade_u
        out = frame_bgr.astype(np.float32)
        if a_shadow is not None:
            w_sh = (a_shadow * (sr[3] / 255.0) * zoom_fade)[..., None]
            out = out * (1.0 - w_sh) + np.array([float(sr[2]), float(sr[1]), float(sr[0])],
                                                dtype=np.float32) * w_sh
        w_line = (a_line * (hr[3] / 255.0) * zoom_fade)[..., None]
        line_bgr = np.array([float(hr[2]), float(hr[1]), float(hr[0])], dtype=np.float32)
        out = out * (1.0 - w_line) + line_bgr * w_line
        return np.clip(out, 0, 255).astype(np.uint8)
