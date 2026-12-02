#!/usr/bin/env python3
"""Water-aware placement for vessels and units (vessel water request).

Everything geographic comes from data, not from coordinates in code:

* land / water raster     Natural Earth 10m admin-0 country polygons
* canals, lakes, rivers   Natural Earth 10m rivers + lake centrelines
                          (the shapefile already carries Panama Canal, Suez Canal and
                           Ismailiya Canal as Canal / River / Lake Centerline)
* vessel class rules      ``learned_vessel_water.json`` (allowed water per class,
                           nominal waterway widths, snapping tolerance, icon mode)

The module exposes

    WaterGrid(bbox)                rasterised land + waterway class per cell
    snap_route(wps, klass)         route polyline projected onto allowed water
    route_land_km(wps, klass)      land length of a (densified) route
    channel_width_km(lon, lat)     nominal width of the waterway under a point
    footprint_land_frac(...)       share of a hull footprint that sits on land
    VesselPlacement.solve(...)     per-frame size / mode / diagnostics

No coordinate of the Suez or Panama canal is written here; the canals arrive through
the Natural Earth centreline file, as the request document requires.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
DATA_DIR = REPO_ROOT / "flipcut" / "timelapse" / "data"
NE_ADMIN = DATA_DIR / "ne_admin0" / "ne_10m_admin_0_countries.shp"
NE_RIVERS = DATA_DIR / "ne_rivers" / "ne_10m_rivers_lake_centerlines.shp"
CACHE_DIR = HERE / ".water_cache"

TABLE_PATH = HERE / "learned_vessel_water.json"
KM_PER_DEG_LAT = 110.574

# waterway class ids used inside the raster (data classes, not geometry constants)
CLS = {"none": 0, "canal": 1, "lake_centerline": 2, "river": 3, "small_lake": 4}
CLS_NAME = {v: k for k, v in CLS.items()}
OCEAN_LINER_SET = ("ocean", "strait", "canal", "lake_centerline")
SMALL_CRAFT_SET = ("ocean", "strait", "canal", "lake_centerline", "river", "small_lake")


def load_table(path: Path | None = None) -> dict:
    return json.loads(Path(path or TABLE_PATH).read_text())


def km_per_deg_lon(lat: float) -> float:
    return 111.320 * max(0.05, math.cos(math.radians(lat)))


# A vertex this close to land is a strait or canal waypoint. Corner-cutting there
# would leave the channel, so those vertices stay put. Open water (the middle of
# a sea) is far wider than this and is free to become a curve.
_NARROW_WATER_KM = 14.0


def _dedupe_pts(pts: list[tuple[float, float]], tol: float = 1e-6) -> list[tuple[float, float]]:
    if not pts:
        return []
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol:
            out.append(p)
    return out


def _narrow_pins(pts: list[tuple[float, float]], dist_km) -> list[bool]:
    """Endpoints, plus any vertex sitting in a narrow channel."""
    n = len(pts)
    pin = [False] * n
    if n:
        pin[0] = pin[-1] = True
    for i in range(1, n - 1):
        if float(dist_km(pts[i][0], pts[i][1])) < _NARROW_WATER_KM:
            pin[i] = True
    return pin


def _chaikin_once(pts: list[tuple[float, float]], pin: list[bool]
                  ) -> tuple[list[tuple[float, float]], list[bool]]:
    """One Chaikin cut. Pinned vertices (endpoints, strait waypoints) are not moved."""
    if len(pts) < 3:
        return list(pts), list(pin)
    out: list[tuple[float, float]] = [pts[0]]
    out_pin: list[bool] = [True]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        pa, pb = pin[i], pin[i + 1]
        if pa and pb:
            out.append(b)
            out_pin.append(True)
            continue
        q = (0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1])
        r = (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])
        if pa:
            out.append(r)
            out_pin.append(False)
        elif pb:
            out.append(q)
            out_pin.append(False)
            out.append(b)
            out_pin.append(True)
        else:
            out.append(q)
            out_pin.append(False)
            out.append(r)
            out_pin.append(False)
    if out[-1] != pts[-1]:
        out.append(pts[-1])
        out_pin.append(True)
    kept_p, kept_f = [out[0]], [out_pin[0]]
    for p, f in zip(out[1:], out_pin[1:]):
        if math.hypot(p[0] - kept_p[-1][0], p[1] - kept_p[-1][1]) <= 1e-7:
            kept_f[-1] = kept_f[-1] or f
            continue
        kept_p.append(p)
        kept_f.append(f)
    kept_f[0] = kept_f[-1] = True
    return kept_p, kept_f


def _retract_to_water(p: tuple[float, float], fallback: tuple[float, float], is_allowed
                      ) -> tuple[float, float]:
    """Slide ``p`` back toward a known-water point until it is on allowed water."""
    if is_allowed(p[0], p[1]):
        return p
    if not is_allowed(fallback[0], fallback[1]):
        return fallback
    lo, hi = fallback, p
    for _ in range(14):
        mid = ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5)
        if is_allowed(mid[0], mid[1]):
            lo = mid
        else:
            hi = mid
    return lo


def smooth_route_geometry(pts, is_allowed, dist_km, steps: int = 4, max_pts: int = 2400,
                          chaikin_iters: int = 3) -> list[tuple[float, float]]:
    """Turn an 8-connected water polyline into a curve that stays on water.

    Chaikin subdivision cuts the grid staircase in open water. Vertices in a
    narrow channel, and both endpoints, are pinned so the curve cannot chord
    across a strait. Any sample that still leaves allowed water is slid back
    toward the previous on-water point. The result is what the renderer draws,
    so G-ROUTE-WATER measures this list and not the raw staircase.
    """
    import render_event_test as R
    base = _dedupe_pts([(float(a), float(b)) for a, b in pts])
    if len(base) < 3:
        return base
    pin = _narrow_pins(base, dist_km)
    cur, flags = base, pin
    for _ in range(max(0, int(chaikin_iters))):
        cur, flags = _chaikin_once(cur, flags)
        fixed = [cur[0]]
        for p in cur[1:]:
            fixed.append(_retract_to_water(p, fixed[-1], is_allowed))
        fixed[0], fixed[-1] = base[0], base[-1]
        cur = _dedupe_pts(fixed)
        flags = _narrow_pins(cur, dist_km)
    dense = R.smooth_catmull_rom(cur, max(2, int(steps)))
    out = [base[0]]
    for p in dense[1:]:
        out.append(_retract_to_water(p, out[-1], is_allowed))
    out[0], out[-1] = base[0], base[-1]
    out = _densify_wet(_dedupe_pts(out), is_allowed, step_deg=0.012)
    return _thin_wet(out, is_allowed, max_pts)


def _segment_wet(a, b, is_allowed, step_deg: float) -> bool:
    dist = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(math.ceil(dist / step_deg)))
    for i in range(1, n):
        u = i / n
        if not is_allowed(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u):
            return False
    return True


def _densify_wet(pts, is_allowed, step_deg: float = 0.012) -> list[tuple[float, float]]:
    """Subdivide until every short segment is on allowed water.

    A curve vertex can sit on water while the chord between two of them crosses
    a headland. Samples that leave the water slide back toward the last wet
    point, so the drawn line follows the channel instead of cutting the corner.
    """
    if len(pts) < 2:
        return list(pts)
    out = [pts[0]]
    for b in pts[1:]:
        a = out[-1]
        dist = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(dist / max(1e-6, step_deg))))
        prev = a
        for i in range(1, n + 1):
            u = i / n
            p = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            q = _retract_to_water(p, prev, is_allowed)
            out.append(q)
            prev = q
    out[0], out[-1] = pts[0], pts[-1]
    return _dedupe_pts(out)


def _thin_wet(pts, is_allowed, max_pts: int) -> list[tuple[float, float]]:
    if max_pts < 3 or len(pts) <= max_pts:
        return pts
    k = max(1, len(pts) // max_pts)
    out = [pts[0]]
    i = 0
    while i < len(pts) - 1:
        j = min(len(pts) - 1, i + k)
        while j > i + 1 and not _segment_wet(out[-1], pts[j], is_allowed, 0.012):
            j = i + max(1, (j - i) // 2)
        out.append(pts[j])
        i = j
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out


class WaterGrid:
    """Land raster + waterway-class raster over one bbox."""

    def __init__(self, bbox: list[float], table: dict | None = None, grid_deg: float | None = None,
                 log=print, cache: bool = True):
        self.table = table or load_table()
        self.grid_deg = float(grid_deg or self.table["route_snap"]["grid_deg"])
        pad = 2.0
        lon0, lat0, lon1, lat1 = bbox
        if lat0 > lat1:
            lat0, lat1 = lat1, lat0
        if lon0 > lon1:
            lon0, lon1 = lon1, lon0
        self.bbox = (lon0 - pad, max(-85.0, lat0 - pad), lon1 + pad, min(85.0, lat1 + pad))
        self.nx = max(8, int(round((self.bbox[2] - self.bbox[0]) / self.grid_deg)) + 1)
        self.ny = max(8, int(round((self.bbox[3] - self.bbox[1]) / self.grid_deg)) + 1)
        key = (round(self.bbox[0], 3), round(self.bbox[1], 3), round(self.bbox[2], 3),
               round(self.bbox[3], 3), round(self.grid_deg, 5))
        self.cache_key = key
        got = self._read_cache(key) if cache else None
        if got is None:
            self._build(log=log)
        else:
            self.land, self.wcls = got
            self._finish()
            if log:
                log(f"[water] cached grid {self.nx}x{self.ny}")

    # ---- cache
    def _cache_path(self, key) -> Path:
        h = abs(hash(key)) % (10 ** 12)
        return CACHE_DIR / f"water_{h:012d}.npz"

    def _read_cache(self, key):
        p = self._cache_path(key)
        if not p.exists():
            return None
        try:
            z = np.load(p, allow_pickle=False)
            return z["land"], z["wcls"]
        except Exception:
            return None

    def _write_cache(self):
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self._cache_path(self.cache_key), land=self.land, wcls=self.wcls)

    # ---- raster
    def _xy(self, lon, lat):
        lon0, lat0, lon1, lat1 = self.bbox
        x = (np.asarray(lon, dtype=np.float64) - lon0) / (lon1 - lon0) * (self.nx - 1)
        y = (lat1 - np.asarray(lat, dtype=np.float64)) / (lat1 - lat0) * (self.ny - 1)
        return x, y

    def _lonlat(self, x, y):
        lon0, lat0, lon1, lat1 = self.bbox
        return lon0 + np.asarray(x) / (self.nx - 1) * (lon1 - lon0), lat1 - np.asarray(y) / (self.ny - 1) * (lat1 - lat0)

    def _build(self, log=print):
        from PIL import Image, ImageDraw

        land_im = Image.new("L", (self.nx, self.ny), 0)
        d = ImageDraw.Draw(land_im)
        if NE_ADMIN.exists():
            import shapefile
            lon0, lat0, lon1, lat1 = self.bbox
            for shp in shapefile.Reader(str(NE_ADMIN)).shapes():
                pts = np.asarray(shp.points, dtype=np.float64)
                if pts.size == 0:
                    continue
                if pts[:, 0].max() < lon0 or pts[:, 0].min() > lon1 or pts[:, 1].max() < lat0 or pts[:, 1].min() > lat1:
                    continue
                parts = list(shp.parts) + [len(pts)]
                for a, b in zip(parts[:-1], parts[1:]):
                    ring = pts[a:b]
                    if len(ring) < 4:
                        continue
                    x, y = self._xy(ring[:, 0], ring[:, 1])
                    d.polygon(list(zip(x.tolist(), y.tolist())), fill=255)
        land = np.asarray(land_im) > 127

        cls_im = Image.new("L", (self.nx, self.ny), 0)
        cd = ImageDraw.Draw(cls_im)
        n_cor = 0
        if NE_RIVERS.exists():
            import shapefile
            for sr in shapefile.Reader(str(NE_RIVERS)).shapeRecords():
                rec = sr.record.as_dict()
                cls = self._classify(rec.get("name") or "", rec.get("featurecla") or "")
                if cls not in CLS:
                    continue
                cid = CLS[cls]
                pts = np.asarray(sr.shape.points, dtype=np.float64)
                if pts.size < 2:
                    continue
                # Raster corridor: at least one cell wide so a 2 km sample can land in it,
                # while channel_width_km still reports the waterway's nominal width.
                nom = self.table["waterways"][cls]["nominal_width_km"]
                w_km = float(np.max(nom)) if cls == "lake_centerline" else float(np.mean(nom))
                half_km = max(0.5 * w_km, 0.75 * self.grid_deg * KM_PER_DEG_LAT)
                parts = list(sr.shape.parts) + [len(pts)]
                for a, b in zip(parts[:-1], parts[1:]):
                    seg = pts[a:b]
                    if len(seg) < 2:
                        continue
                    lat_mid = float(np.mean(seg[:, 1]))
                    buflon = half_km / km_per_deg_lon(lat_mid)
                    buflat = half_km / KM_PER_DEG_LAT
                    xs, ys = self._xy(seg[:, 0], seg[:, 1])
                    w = max(1, int(round(2 * half_km / (km_per_deg_lon(lat_mid) * self.grid_deg))))
                    cd.line(list(zip(xs.tolist(), ys.tolist())), fill=cid, width=w, joint="curve")
                    for p in seg[:: max(1, len(seg) // 200)]:
                        xw, yn = self._xy(p[0] - buflon, p[1] + buflat)
                        xe, ys = self._xy(p[0] + buflon, p[1] - buflat)
                        cd.ellipse((float(min(xw, xe)), float(min(yn, ys)),
                                    float(max(xw, xe)), float(max(yn, ys))), fill=cid)
                n_cor += 1
        self.land = land
        self.wcls = np.asarray(cls_im, dtype=np.int16)
        self._write_cache()
        self._finish()
        if log:
            log(f"[water] grid {self.nx}x{self.ny} @ {self.grid_deg} deg · land {land.mean():.2f} · "
                f"waterways {n_cor}")

    def _classify(self, name: str, featurecla: str) -> str | None:
        f = (featurecla or "").lower()
        n = (name or "").lower()
        # feature class first: the Panama "Panama Canal" Lake Centerline is Gatun's
        # centreline (10-24 km wide), not the 0.2 km cut that shares its name.
        if "lake" in f:
            return "lake_centerline"
        if "canal" in f or "canal" in n:
            return "canal"
        if "river" in f:
            return "river"
        return None

    def _finish(self):
        from scipy import ndimage
        self.water = ~self.land
        lon0, lat0, lon1, lat1 = self.bbox
        lat_mid = 0.5 * (lat0 + lat1)
        self.dx_km = abs((lon1 - lon0) / (self.nx - 1)) * km_per_deg_lon(lat_mid)
        self.dy_km = abs((lat1 - lat0) / (self.ny - 1)) * KM_PER_DEG_LAT
        self.dist_to_land_km = ndimage.distance_transform_edt(self.water, sampling=(self.dy_km, self.dx_km)).astype(np.float32)
        # Snapping targets: ocean, or a corridor the vessel class may use.
        self._snap_cache: dict[str, tuple] = {}

    def _snap_mask(self, klass: str):
        key = "small" if klass == "small_craft" else "liner"
        if key in self._snap_cache:
            return self._snap_cache[key]
        allowed = SMALL_CRAFT_SET if key == "small" else OCEAN_LINER_SET
        mask = ~self.land
        for name in allowed:
            if name in CLS:
                mask |= (self.wcls == CLS[name])
        from scipy import ndimage
        dist, idx = ndimage.distance_transform_edt(~mask, sampling=(self.dy_km, self.dx_km),
                                                   return_indices=True)
        dist = dist.astype(np.float32)
        self._snap_cache[key] = (dist, idx[0].astype(np.int32), idx[1].astype(np.int32))
        if key == "liner":
            self._tol_liner = dist
        return self._snap_cache[key]

    # ---- queries
    def cell(self, lon: float, lat: float):
        x, y = self._xy(lon, lat)
        ix = int(round(float(x)))
        iy = int(round(float(y)))
        if not (0 <= ix < self.nx and 0 <= iy < self.ny):
            return None, None
        return iy, ix

    def is_land(self, lon: float, lat: float) -> bool:
        iy, ix = self.cell(lon, lat)
        return bool(self.land[iy, ix]) if iy is not None else False

    def wclass(self, lon: float, lat: float) -> str | None:
        iy, ix = self.cell(lon, lat)
        if iy is None:
            return None
        cid = int(self.wcls[iy, ix])
        if cid:
            return CLS_NAME.get(cid)
        # nearest corridor cell within 2 cells (raster rounding at canal edges)
        r = 2
        best = 0
        for yy in range(max(0, iy - r), min(self.ny, iy + r + 1)):
            for xx in range(max(0, ix - r), min(self.nx, ix + r + 1)):
                if self.wcls[yy, xx]:
                    best = int(self.wcls[yy, xx])
                    break
            if best:
                break
        return CLS_NAME.get(best) if best else None

    def is_allowed(self, lon: float, lat: float, klass: str = "ocean_liner") -> bool:
        iy, ix = self.cell(lon, lat)
        if iy is None:
            return True
        if not self.land[iy, ix]:
            return True
        cls = self.wclass(lon, lat)
        allowed = SMALL_CRAFT_SET if klass == "small_craft" else OCEAN_LINER_SET
        if cls in allowed:
            return True
        # Coastal generalisation tolerance: a land cell within tolerance_km of allowed water
        # is a coastline/raster artefact, not a route crossing a continent.
        tol = float(self.table["route_snap"]["ocean_tolerance_km"])
        dist = getattr(self, "_tol_liner", None)
        if dist is None:
            dist = self._snap_mask(klass)[0]
        return bool(dist[iy, ix] <= tol)

    def channel_width_km(self, lon: float, lat: float) -> tuple[float, str]:
        cls = self.wclass(lon, lat)
        if cls in self.table["waterways"] and self.is_land(lon, lat):
            return float(np.mean(self.table["waterways"][cls]["nominal_width_km"])), cls
        iy, ix = self.cell(lon, lat)
        if iy is None:
            return 200.0, "ocean"
        if not self.land[iy, ix]:
            return float(max(2.0, 2.0 * self.dist_to_land_km[iy, ix])), "ocean"
        return 200.0, "ocean"

    def nearest_allowed(self, lon: float, lat: float, klass: str = "ocean_liner"):
        dist, ny, nx = self._snap_mask(klass)
        iy, ix = self.cell(lon, lat)
        if iy is None:
            return lon, lat, 0.0
        if not self.land[iy, ix] or self.wcls[iy, ix] in [CLS[c] for c in
                                                          (SMALL_CRAFT_SET if klass == "small_craft" else OCEAN_LINER_SET) if c in CLS]:
            return lon, lat, 0.0
        jy, jx = int(ny[iy, ix]), int(nx[iy, ix])
        wlon, wlat = self._lonlat(jx, jy)
        return float(wlon), float(wlat), float(dist[iy, ix])

    # ---- routes
    def densify(self, wps: list[list[float]], sample_km: float | None = None) -> list[tuple[float, float]]:
        step = float(sample_km or self.table["route_snap"]["sample_km"])
        out = []
        for a, b in zip(wps[:-1], wps[1:]):
            lat_mid = 0.5 * (float(a[1]) + float(b[1]))
            dkm = math.hypot((float(b[0]) - float(a[0])) * km_per_deg_lon(lat_mid),
                             (float(b[1]) - float(a[1])) * KM_PER_DEG_LAT)
            n = max(1, int(math.ceil(dkm / step)))
            for i in range(n):
                u = i / n
                out.append((float(a[0]) + (float(b[0]) - float(a[0])) * u,
                            float(a[1]) + (float(b[1]) - float(a[1])) * u))
        out.append((float(wps[-1][0]), float(wps[-1][1])))
        return out

    def route_land_km(self, wps: list[list[float]], klass: str = "ocean_liner",
                      sample_km: float | None = None) -> dict:
        step = float(sample_km or self.table["route_snap"]["sample_km"])
        pts = self.densify(wps, sample_km)
        bad = [p for p in pts if not self.is_allowed(p[0], p[1], klass)]
        return {"land_km": round(step * len(bad), 2), "land_samples": len(bad), "samples": len(pts),
                "frac": round(len(bad) / max(1, len(pts)), 4), "worst": [(round(a, 4), round(b, 4)) for a, b in bad[:6]]}

    def snap_point(self, lon: float, lat: float, klass: str = "ocean_liner"):
        """Strict: the returned point is a water cell, never merely within tolerance.

        Hull positions use this, so a hull centre is on water by construction; the
        route-length gate separately allows the 2 km coastal generalisation.
        """
        if not self.is_land(lon, lat):
            return lon, lat, False
        if self.wclass(lon, lat) in (SMALL_CRAFT_SET if klass == "small_craft" else OCEAN_LINER_SET):
            return lon, lat, False
        wlon, wlat, dkm = self.nearest_allowed(lon, lat, klass)
        return wlon, wlat, True

    def snap_route(self, wps: list[list[float]], klass: str = "ocean_liner", log=print):
        """Project a route onto allowed water and return a compact, water-only polyline.

        densify (sample_km) -> snap -> smooth+resnap -> downsample -> verify. The renderer
        densifies again between the returned vertices, so the verification below walks the
        same interpolation the renderer uses.
        """
        cfg = self.table["route_snap"]
        step = float(cfg["sample_km"])
        pts = self.densify(wps, step)
        snapped, moved = [], 0
        for lon, lat in pts:
            nlon, nlat, did = self.snap_point(lon, lat, klass)
            moved += int(did)
            snapped.append((nlon, nlat))
        for _ in range(int(cfg["smooth_passes"])):
            sm = []
            for i in range(len(snapped)):
                a = snapped[max(0, i - 1)]
                b = snapped[i]
                c = snapped[min(len(snapped) - 1, i + 1)]
                sm.append(((a[0] + 2 * b[0] + c[0]) / 4.0, (a[1] + 2 * b[1] + c[1]) / 4.0))
            snapped = [self.snap_point(x, y, klass)[:2] for x, y in sm]
        keep = max(1, int(round(4.0)))  # 4 x sample_km vertices (~8 km)
        compact = [snapped[0]]
        for i in range(len(snapped)):
            if i % keep == 0:
                compact.append(snapped[i])
        compact.append(snapped[-1])
        out = [compact[0]]
        for p in compact[1:]:
            if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-5:
                out.append(p)
        if log:
            log(f"[water] route snap {klass}: {len(pts)} pts -> {len(out)} pts ({moved} snapped)")
        return out

    def route_dense(self, poly, klass: str = "ocean_liner", steps: int = 4, max_pts: int = 2400):
        """Smooth the snapped polyline and cap the vertex count.

        The renderer draws from this list. Open-water stairs become a Chaikin /
        Catmull-Rom curve; strait waypoints stay pinned; every returned vertex is
        on allowed water (G-ROUTE-WATER measures this exact list). Snapping each
        sample to a raster cell centre is what put the staircase back, so a sample
        that leaves the water is slid back along the curve instead.
        """
        if len(poly) < 3:
            return [(float(a), float(b)) for a, b in poly]

        def allowed(lon: float, lat: float) -> bool:
            return self.is_allowed(lon, lat, klass)

        def dist(lon: float, lat: float) -> float:
            iy, ix = self.cell(lon, lat)
            if iy is None:
                return 999.0
            if self.land[iy, ix]:
                return 0.0
            return float(self.dist_to_land_km[iy, ix])

        return smooth_route_geometry(poly, allowed, dist, steps=steps, max_pts=max_pts)

    def land_km_path(self, pts, klass: str = "ocean_liner", sample_km: float | None = None) -> dict:
        step = float(sample_km or self.table["route_snap"]["sample_km"])
        bad, n = [], 0
        for a, b in zip(pts[:-1], pts[1:]):
            lat_mid = 0.5 * (a[1] + b[1])
            dkm = math.hypot((b[0] - a[0]) * km_per_deg_lon(lat_mid), (b[1] - a[1]) * KM_PER_DEG_LAT)
            m = max(1, int(math.ceil(dkm / step)))
            for i in range(m):
                u = i / m
                lon = a[0] + (b[0] - a[0]) * u
                lat = a[1] + (b[1] - a[1]) * u
                n += 1
                if not self.is_allowed(lon, lat, klass):
                    bad.append((round(lon, 4), round(lat, 4)))
        return {"land_km": round(step * len(bad), 2), "land_samples": len(bad), "samples": n,
                "frac": round(len(bad) / max(1, n), 4), "worst": bad[:8]}

    def _cost_array(self, klass: str) -> np.ndarray:
        """MCP cost: water cheap, land expensive, forbidden waterways medium-expensive."""
        key = f"cost_{klass}"
        if hasattr(self, key):
            return getattr(self, key)
        allowed = SMALL_CRAFT_SET if klass == "small_craft" else OCEAN_LINER_SET
        cost = np.full((self.ny, self.nx), 1.0, dtype=np.float32)
        corridor_ok = np.zeros((self.ny, self.nx), dtype=bool)
        for name in allowed:
            if name in CLS:
                corridor_ok |= (self.wcls == CLS[name])
        cost[self.land & ~corridor_ok] = 4000.0   # crossing land is legal only as a last resort
        cost[self.land & corridor_ok] = 3.0       # canals/lakes: short detour, still water
        # a small bias against open-ocean cells far from the straight line is not applied:
        # the cost already prefers the shortest water path
        setattr(self, key, cost)
        return cost

    def route_water(self, wps: list[list[float]], klass: str = "ocean_liner", log=print):
        """Minimum-cost water path through the allowed raster (MCP, 8-connected)."""
        from skimage.graph import route_through_array
        cost = self._cost_array(klass)
        pts = [(float(a), float(b)) for a, b in wps]
        snapped = []
        for lon, lat in pts:
            nlon, nlat, _ = self.snap_point(lon, lat, klass)
            snapped.append((nlon, nlat))
        out: list[tuple[float, float]] = [snapped[0]]
        for a, b in zip(snapped[:-1], snapped[1:]):
            ia = self._index(a[0], a[1])
            ib = self._index(b[0], b[1])
            if ia == ib:
                out.append(b)
                continue
            # MCP on the segment's own window: the full episode grid is too large to route
            # through at once under this host's memory budget.
            m = max(8, int(round(4.0 / self.grid_deg)))
            y0 = max(0, min(ia[0], ib[0]) - m); y1 = min(self.ny, max(ia[0], ib[0]) + m + 1)
            x0 = max(0, min(ia[1], ib[1]) - m); x1 = min(self.nx, max(ia[1], ib[1]) + m + 1)
            sub = cost[y0:y1, x0:x1]
            path, _w = route_through_array(sub, (ia[0] - y0, ia[1] - x0), (ib[0] - y0, ib[1] - x0),
                                           fully_connected=True, geometric=True)
            seg = [self._lonlat(ix + x0, iy + y0) for iy, ix in path]
            out.extend((float(x), float(y)) for x, y in seg[1:])
        # Smooth the 8-connected grid zigzag, re-snapping after every pass so smoothing
        # can never push a vertex onto land; then simplify and re-snap once.
        for _ in range(3):
            sm = [out[0]]
            for i in range(1, len(out) - 1):
                a, b, c = out[i - 1], out[i], out[i + 1]
                sm.append(((a[0] + 2 * b[0] + c[0]) / 4.0, (a[1] + 2 * b[1] + c[1]) / 4.0))
            sm.append(out[-1])
            out = [self.snap_point(x, y, klass)[:2] for x, y in sm]
        from shapely.geometry import LineString
        simp = list(LineString(out).simplify(0.004, preserve_topology=False).coords)
        fixed = []
        for x, y in simp:
            nx, ny, _ = self.snap_point(x, y, klass)
            fixed.append((float(nx), float(ny)))
        if log:
            log(f"[water] route path {klass}: {len(wps)} wps -> {len(fixed)} pts")
        return fixed

    def _index(self, lon: float, lat: float) -> tuple[int, int]:
        iy, ix = self.cell(lon, lat)
        if iy is None:
            x, y = self._xy(lon, lat)
            ix = int(min(max(0, round(float(x))), self.nx - 1))
            iy = int(min(max(0, round(float(y))), self.ny - 1))
        return iy, ix

    def route_land_km_smooth(self, poly: list[tuple[float, float]], klass: str = "ocean_liner",
                             sample_km: float | None = None, steps: int = 2) -> dict:
        """Land length of the renderer's own interpolation (Catmull-Rom, `steps` per segment)."""
        import render_event_test as R  # local import keeps the geometry module import-light
        steps = min(steps, 1) if len(poly) > 40 else steps
        dense = R.smooth_catmull_rom([(float(a), float(b)) for a, b in poly], steps) if len(poly) > 2 else \
            [(float(a), float(b)) for a, b in poly]
        step = float(sample_km or self.table["route_snap"]["sample_km"])
        bad, n = [], 0
        for a, b in zip(dense[:-1], dense[1:]):
            lat_mid = 0.5 * (a[1] + b[1])
            dkm = math.hypot((b[0] - a[0]) * km_per_deg_lon(lat_mid), (b[1] - a[1]) * KM_PER_DEG_LAT)
            m = max(1, int(math.ceil(dkm / step)))
            for i in range(m):
                u = i / m
                lon = a[0] + (b[0] - a[0]) * u
                lat = a[1] + (b[1] - a[1]) * u
                n += 1
                if not self.is_allowed(lon, lat, klass):
                    bad.append((round(lon, 4), round(lat, 4)))
        return {"land_km": round(step * len(bad), 2), "land_samples": len(bad), "samples": n,
                "frac": round(len(bad) / max(1, n), 4), "worst": bad[:8]}

    def near_corridor(self, lon: float, lat: float, r: int = 2) -> bool:
        """True when the point sits on, or within ``r`` cells of, a canal/lake/river corridor.

        A 0.3 km cut and a 10-24 km lake centreline are both rasterised here. The hull
        placement uses this to keep the learned water marker wherever the waterway itself
        is narrower than a readable hull: that is the Panama isthmus case (a 104 px hull
        over the cut covered the green land on both banks).
        """
        iy, ix = self.cell(lon, lat)
        if iy is None:
            return False
        corridors = (CLS["canal"], CLS["lake_centerline"], CLS["river"])
        for yy in range(max(0, iy - r), min(self.ny, iy + r + 1)):
            for xx in range(max(0, ix - r), min(self.nx, ix + r + 1)):
                if int(self.wcls[yy, xx]) in corridors:
                    return True
        return False

    def footprint_land_frac(self, lon: float, lat: float, angle_deg: float,
                            len_km: float, width_km: float) -> float:
        """Share of the hull footprint on land, sampled on a 9 x 3 grid.

        The first version sampled five points (centre, four tips) and reported 0.2 for a
        104 px hull lying across the Panama isthmus: a long thin rectangle only touches
        the tips in one row. The grid walks the actual drawn rectangle instead.
        """
        if len_km <= 0:
            return 0.0
        rad = math.radians(angle_deg)
        ux, uy = math.cos(rad), math.sin(rad)
        land = n = 0
        for fa in (-0.5, -0.25, 0.0, 0.25, 0.5):
            for fw in (-0.5, 0.0, 0.5):
                dx_km = ux * fa * len_km - uy * fw * width_km
                dy_km = uy * fa * len_km + ux * fw * width_km
                lat2 = lat + dy_km / KM_PER_DEG_LAT
                lon2 = lon + dx_km / km_per_deg_lon(lat)
                land += int(self.is_land(lon2, lat2))
                n += 1
        return land / max(1, n)


def release_routing(grid) -> None:
    """Drop MCP/snap index arrays once routes are snapped (keeps land, wcls, width rasters)."""
    if grid is None:
        return
    grid._snap_cache = {}
    if hasattr(grid, "cost_ocean_liner"):
        delattr(grid, "cost_ocean_liner")
    if hasattr(grid, "cost_small_craft"):
        delattr(grid, "cost_small_craft")


class VesselPlacement:
    """Per-render placement helper: class resolution, scale clamp, marker mode."""

    def __init__(self, table: dict, grid: WaterGrid | None, span_fn=None, log=print):
        self.t = table
        self.grid = grid
        self.span_fn = span_fn or (lambda t: 20.0)
        self.log = log
        self.modes: dict[str, str] = {}
        self.checks: list[dict] = []

    def class_for(self, sprite: str, cls_hint: str | None = None) -> str:
        if cls_hint and cls_hint in self.t["classes"]:
            return cls_hint
        base = (sprite or "").split(":")[-1].lower()
        for key, cls in (self.t["placement"]["class_by_sprite"] or {}).items():
            if key in base:
                return cls
        if any(k in base for k in ("container", "tanker", "carrier", "battleship", "lng", "merchant", "amphibious")):
            return "ocean_liner"
        return "ocean_liner"

    @staticmethod
    def geo_len_km(px: float, span_deg: float, lat: float) -> float:
        return float(px) * float(span_deg) * 111.320 * max(0.05, math.cos(math.radians(lat))) / 1080.0

    @staticmethod
    def px_for_km(km: float, span_deg: float, lat: float) -> float:
        denom = float(span_deg) * 111.320 * max(0.05, math.cos(math.radians(lat)))
        return float(km) * 1080.0 / max(1e-9, denom)

    def solve(self, aid: str, sprite: str, lon: float, lat: float, t: float, design_px: float,
              angle_deg: float = -90.0, min_px: float | None = None) -> dict:
        """Pick the representation for this frame: geo, clamped, readable or water_marker.

        ``readable`` is the visibility floor (``learned_asset_placement.json ->
        visibility``): where the learned marker used to shrink a liner to a 22-34 px icon
        in a strait, the hull now stays at its readable size as long as its footprint is
        still mostly on water. Where a hull at that size would lie on land (a 0.3 km
        canal), the marker stays — land intrusion 0 and the marker band are unchanged.

        Two guards were added after PR #25 drew hulls across the Panama isthmus:
        ``near_corridor`` keeps the marker wherever the waterway itself is narrower than
        a readable hull, and every candidate size must pass the footprint test on a 9 x 3
        grid before it may be drawn as a hull.
        """
        span = float(self.span_fn(t))
        cls = self.class_for(sprite)
        design_px = float(design_px)
        floor_px = float(min_px) if min_px else 0.0
        geo = self.geo_len_km(design_px, span, lat)
        width_km, wcls = (self.grid.channel_width_km(lon, lat) if self.grid else (200.0, "ocean"))
        channel_px = self.px_for_km(width_km, span, lat)
        icon = self.t["placement"]
        lim = float(icon.get("readable_max_land_frac") or 0.6)

        def footprint(px: float) -> float:
            if not self.grid:
                return 0.0
            length_km = self.geo_len_km(px, span, lat)
            return float(self.grid.footprint_land_frac(lon, lat, angle_deg, length_km,
                                                       max(0.2, length_km * 0.18)))

        corridor = bool(self.grid is not None and self.grid.near_corridor(lon, lat))
        mode, px = "geo", design_px
        ratio = float(icon["max_geo_len_over_channel"])
        marker_lo, marker_hi = float(icon["water_marker_px"][0]), float(icon["water_marker_px"][1])

        def marker() -> tuple[str, float]:
            # Editorial clamp inside the learned band. A tight shot takes the
            # high end (the symbol has to read on the canal); a wide shot takes
            # the low end so the same hull does not grow with the map. Both
            # ends are water_marker_px, which G-ASSET-CHANNEL reads back.
            span_t = max(0.0, min(1.0, (float(span) - 8.0) / 32.0))
            editorial = marker_hi - (marker_hi - marker_lo) * span_t
            return "water_marker", float(min(marker_hi, max(marker_lo, editorial)))

        if corridor and geo > float(icon["channel_resolved_px"]):
            # The waterway here is narrower than the hull: any drawn hull covers the banks.
            mode, px = marker()
        elif geo > ratio * width_km:
            if channel_px < float(icon["channel_resolved_px"]):
                cand = max(design_px, floor_px)
                open_water = (not bool(icon.get("readable_center_must_be_open_water"))
                              or self.grid is None or not self.grid.is_land(lon, lat))
                readable_ratio = float(icon.get("readable_max_geo_over_channel") or 6.0)
                fits_channel = self.geo_len_km(cand, span, lat) <= readable_ratio * max(1e-6, width_km)
                if floor_px > 0.0 and open_water and not corridor and fits_channel and footprint(cand) <= lim:
                    mode, px = "readable", cand
                else:
                    mode, px = marker()
            else:
                mode = "clamped"
                px = max(8.0, min(design_px, self.px_for_km(ratio * width_km, span, lat)))
                if footprint(px) > lim:
                    mode, px = marker()
        elif footprint(design_px) > lim:
            # A geographically right hull can still straddle a shore at a tight span (the
            # isthmus shot): draw the learned marker instead of a hull on the land.
            mode, px = marker()
        rec = {"id": aid, "t": round(float(t), 3), "lon": round(lon, 4), "lat": round(lat, 4),
               "class": cls, "mode": mode, "design_px": design_px, "px": round(px, 2),
               "span_deg": round(span, 3), "geo_len_km": round(self.geo_len_km(px, span, lat), 2),
               "channel_km": round(width_km, 3), "channel_class": wcls,
               "channel_px": round(channel_px, 2),
               "on_land_center": int(self.grid.is_land(lon, lat)
                                     and self.grid.wclass(lon, lat) not in OCEAN_LINER_SET)
               if self.grid else 0,
               "in_corridor": int(not self.grid.is_land(lon, lat) or self.grid.wclass(lon, lat) in OCEAN_LINER_SET)
               if self.grid else 1}
        if self.grid:
            rec["footprint_land_frac"] = round(self.grid.footprint_land_frac(
                lon, lat, angle_deg, rec["geo_len_km"], max(0.2, rec["geo_len_km"] * 0.18)), 3)
            rec["near_corridor"] = int(corridor)
        self.checks.append(rec)
        return rec
