"""Screen-space anti-aliased vector border renderer (zero raster LOD shimmer).

Renders Chaikin-smoothed country borders directly in screen space on a 2x supersampled
subpixel (shift=4 -> 32x subpixel grid) mask per frame, then composites once so shared
borders never double-darken and zoom/pan transitions remain temporally rock-solid.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np

W, H = 1080, 1920
VECTOR_BORDER_OUTER_PX_1080 = 2.4
VECTOR_BORDER_INNER_PX_1080 = 1.15


def lat_to_merc_y(lat: float) -> float:
    lat = max(-85.0511, min(85.0511, float(lat)))
    s = math.sin(math.radians(lat))
    return 0.5 - math.log((1.0 + s) / (1.0 - s)) / (4.0 * math.pi)


class VectorBorderLayer:
    """Pre-projected Mercator country border rings with fast frustum culling."""

    def __init__(self, geojson_paths: list[Path]):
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
        outer_px: float = VECTOR_BORDER_OUTER_PX_1080,
        inner_px: float = VECTOR_BORDER_INNER_PX_1080,
        supersample: int = 2,
    ) -> np.ndarray:
        if not self.rings:
            return frame_bgr
        h, w = frame_bgr.shape[:2]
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

        m_out = np.zeros((h * supersample, w * supersample), dtype=np.uint8)
        m_in = np.zeros((h * supersample, w * supersample), dtype=np.uint8)
        t_out = max(1, int(round(outer_px * supersample)))
        t_in = max(1, int(round(inner_px * supersample)))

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
                cv2.polylines(m_out, [pts], isClosed=is_closed, color=255, thickness=t_out, lineType=cv2.LINE_AA, shift=shift)
                cv2.polylines(m_in, [pts], isClosed=is_closed, color=255, thickness=t_in, lineType=cv2.LINE_AA, shift=shift)
                drawn += 1

        if drawn == 0:
            return frame_bgr

        if supersample > 1:
            a_out = cv2.resize(m_out, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
            a_in = cv2.resize(m_in, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        else:
            a_out = m_out.astype(np.float32) / 255.0
            a_in = m_in.astype(np.float32) / 255.0

        # Smooth opacity fade at continent scale so dense interior borders stay calm
        fade_u = max(0.0, min(1.0, (span_lon_deg - 28.0) / 54.0))
        zoom_fade = 1.0 - 0.40 * fade_u
        w_out = (a_out * (0.56 * zoom_fade))[..., None]
        w_in = (a_in * (0.66 * zoom_fade))[..., None]

        # BGR: dark outer casing (14, 12, 10), warm ivory inner hairline (220, 240, 248)
        out = frame_bgr.astype(np.float32)
        out = out * (1.0 - w_out) + np.array([14.0, 12.0, 10.0], dtype=np.float32) * w_out
        out = out * (1.0 - w_in) + np.array([220.0, 240.0, 248.0], dtype=np.float32) * w_in
        return np.clip(out, 0, 255).astype(np.uint8)
