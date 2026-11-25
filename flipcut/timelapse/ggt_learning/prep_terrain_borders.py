#!/usr/bin/env python3
"""Preprocess DEM hillshade base-map tiles + smoothed polygon borders (no GDAL/rasterio).

Fixes two chronic defects in map shorts:
  1) Flat 2D basemap look -> multi-directional Horn hillshade + hypsometric relief + bathymetry
     from public AWS Mapzen Terrarium elevation tiles (SRTM + ETOPO1 + ArcticDEM).
  2) Stair-step right-angle polygon borders -> topology-preserving simplification + iterative
     Chaikin corner-cutting smoothing + 2x supersampled anti-aliased border rendering.

Uses only stdlib + numpy + PIL + cv2 + shapely + pyshp (shapefile), modest CPU & cached tiles.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import shapefile
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, MultiPolygon, shape, mapping
from shapely.ops import transform as shp_transform

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "flipcut" / "timelapse" / "data"
CACHE_DEM = DATA_DIR / "cache_dem"
DEFAULT_SHP = DATA_DIR / "ne_admin0" / "ne_10m_admin_0_countries.shp"

TERRARIUM_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"

PALETTES = {
    "modern_geo": {
        "sea_deep": np.array([18, 66, 86], dtype=np.float32),
        "sea_shallow": np.array([42, 108, 130], dtype=np.float32),
        "land_low": np.array([76, 92, 54], dtype=np.float32),
        "land_mid": np.array([104, 100, 62], dtype=np.float32),
        "land_high": np.array([138, 122, 86], dtype=np.float32),
        "land_peak": np.array([186, 178, 160], dtype=np.float32),
        "border_outer": (10, 12, 14, 230),
        "border_inner": (250, 245, 224, 185),
    },
    "historical_war": {
        "sea_deep": np.array([42, 84, 108], dtype=np.float32),
        "sea_shallow": np.array([92, 134, 152], dtype=np.float32),
        "land_low": np.array([148, 132, 98], dtype=np.float32),
        "land_mid": np.array([168, 146, 106], dtype=np.float32),
        "land_high": np.array([142, 114, 78], dtype=np.float32),
        "land_peak": np.array([196, 184, 162], dtype=np.float32),
        "border_outer": (26, 20, 16, 230),
        "border_inner": (255, 248, 230, 175),
    },
    "biblical": {
        "sea_deep": np.array([56, 98, 118], dtype=np.float32),
        "sea_shallow": np.array([104, 144, 160], dtype=np.float32),
        "land_low": np.array([164, 148, 112], dtype=np.float32),
        "land_mid": np.array([178, 156, 114], dtype=np.float32),
        "land_high": np.array([150, 120, 82], dtype=np.float32),
        "land_peak": np.array([205, 194, 170], dtype=np.float32),
        "border_outer": (34, 24, 18, 225),
        "border_inner": (252, 242, 218, 170),
    },
}


def lat_to_merc_y(lat: float) -> float:
    r = math.radians(max(-85.0511, min(85.0511, lat)))
    return (1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0


def fetch_terrarium_tile(z: int, x: int, y: int, cache_dir: Path, tries: int = 4) -> np.ndarray:
    p = cache_dir / f"terrarium_{z}_{x}_{y}.png"
    if p.is_file() and p.stat().st_size > 200:
        im = Image.open(p).convert("RGB")
        return np.asarray(im, dtype=np.float32)
    url = TERRARIUM_URL.format(z=z, x=x, y=y)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "FlipCut-DEM-Prep/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                b = resp.read()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b)
            im = Image.open(io.BytesIO(b)).convert("RGB")
            return np.asarray(im, dtype=np.float32)
        except Exception as exc:
            last = exc
            time.sleep(0.5 * (i + 1))
    raise RuntimeError(f"Failed Terrarium tile {z}/{x}/{y}: {last}")


def decode_terrarium_m(rgb: np.ndarray) -> np.ndarray:
    return (rgb[:, :, 0] * 256.0 + rgb[:, :, 1] + rgb[:, :, 2] / 256.0) - 32768.0


def multi_hillshade(elev_m: np.ndarray, pixel_res_m: float, z_exag: float = 2.6) -> np.ndarray:
    """4-azimuth weighted Horn hillshade -> [0, 1] float32."""
    dz_dy, dz_dx = np.gradient(elev_m * z_exag, pixel_res_m)
    slope = np.arctan(np.hypot(dz_dx, dz_dy))
    aspect = np.arctan2(dz_dy, -dz_dx)
    alt = math.radians(42.0)
    azimuths_deg = [(315.0, 0.45), (270.0, 0.25), (360.0, 0.15), (45.0, 0.15)]
    hs = np.zeros_like(elev_m, dtype=np.float32)
    for az_d, w in azimuths_deg:
        az = math.radians(az_d)
        val = (
            math.sin(alt) * np.cos(slope)
            + math.cos(alt) * np.sin(slope) * np.cos(az - aspect)
        )
        hs += w * np.clip(val, 0.0, 1.0)
    return np.clip(hs, 0.0, 1.0)


def render_hypsometric_hillshade(elev_m: np.ndarray, hs: np.ndarray, pal_name: str) -> Image.Image:
    pal = PALETTES[pal_name]
    H, W = elev_m.shape
    out = np.zeros((H, W, 3), dtype=np.float32)

    is_sea = elev_m < 0.0
    # Bathymetry
    depth = np.clip(-elev_m / 4500.0, 0.0, 1.0)
    sea_t = (1.0 - depth)[..., None]
    sea_rgb = pal["sea_deep"] * (1.0 - sea_t) + pal["sea_shallow"] * sea_t
    # Subtle seabed relief
    sea_shade = 0.85 + 0.25 * (hs[..., None] - 0.5)
    out[is_sea] = (sea_rgb * sea_shade)[is_sea]

    # Land hypsometric ramp (0m -> 400m -> 1400m -> 3200m+)
    e = np.clip(elev_m, 0.0, 4500.0)
    land_rgb = np.zeros((H, W, 3), dtype=np.float32)
    t1 = np.clip(e / 450.0, 0.0, 1.0)[..., None]
    t2 = np.clip((e - 450.0) / 1100.0, 0.0, 1.0)[..., None]
    t3 = np.clip((e - 1550.0) / 2200.0, 0.0, 1.0)[..., None]
    land_rgb = pal["land_low"] * (1.0 - t1) + pal["land_mid"] * t1
    land_rgb = land_rgb * (1.0 - t2) + pal["land_high"] * t2
    land_rgb = land_rgb * (1.0 - t3) + pal["land_peak"] * t3

    # Crisp slope contrast + gentle ambient occlusion feel
    shade = np.clip(0.56 + 0.84 * hs, 0.35, 1.25)[..., None]
    out[~is_sea] = (land_rgb * shade)[~is_sea]

    # Subtle coastal shoreline highlight (0m..+18m)
    coast = (elev_m >= 0.0) & (elev_m <= 18.0)
    out[coast] = out[coast] * 0.88 + np.array([210.0, 200.0, 170.0], dtype=np.float32) * 0.12

    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")


def chaikin_ring(coords: list[tuple[float, float]], iterations: int = 2) -> list[tuple[float, float]]:
    """Chaikin corner-cutting on a closed ring to remove stair-step right angles."""
    if len(coords) < 4:
        return coords
    pts = list(coords[:-1] if coords[0] == coords[-1] else coords)
    for _ in range(iterations):
        if len(pts) < 3:
            break
        nxt = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            nxt.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            nxt.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        pts = nxt
    pts.append(pts[0])
    return pts


def smooth_polygon_px(geom_px: Polygon | MultiPolygon, simplify_px: float = 1.6, chaikin_iters: int = 2):
    """Simplify in pixel space (removing staircase artifacts) then Chaikin-smooth."""
    if simplify_px > 0:
        geom_px = geom_px.simplify(simplify_px, preserve_topology=True)
    polys = geom_px.geoms if isinstance(geom_px, MultiPolygon) else [geom_px]
    out_polys = []
    for g in polys:
        if not isinstance(g, Polygon) or g.is_empty or g.area < 4.0:
            continue
        ext = chaikin_ring(list(g.exterior.coords), iterations=chaikin_iters)
        ints = [chaikin_ring(list(r.coords), iterations=chaikin_iters) for r in g.interiors if len(r.coords) >= 4]
        try:
            pg = Polygon(ext, ints)
            if not pg.is_valid:
                pg = pg.buffer(0)
            if not pg.is_empty:
                out_polys.append(pg)
        except Exception:
            out_polys.append(g)
    if not out_polys:
        return geom_px
    return MultiPolygon(out_polys) if len(out_polys) > 1 else out_polys[0]


def load_geoms_in_bbox(source_path: Path, bbox: tuple[float, float, float, float]) -> list[tuple[str, object]]:
    lon0, lat0, lon1, lat1 = bbox
    pad = 2.0
    from shapely.geometry import box as shp_box
    clip_box = shp_box(lon0 - pad, lat0 - pad, lon1 + pad, lat1 + pad)
    out = []
    if source_path.suffix.lower() == ".shp":
        sf = shapefile.Reader(str(source_path))
        fields = [f[0] for f in sf.fields[1:]]
        name_idx = next((i for i, f in enumerate(fields) if f.upper() in ("NAME", "ADMIN", "SOVEREIGNT")), 0)
        for sr in sf.iterShapeRecords():
            g = shape(sr.shape.__geo_interface__)
            if not g.intersects(clip_box):
                continue
            inter = g.intersection(clip_box)
            if not inter.is_empty:
                out.append((str(sr.record[name_idx]), inter))
    else:
        gj = json.loads(source_path.read_text(encoding="utf-8"))
        for feat in gj.get("features", []):
            geom = feat.get("geometry")
            if not geom:
                continue
            g = shape(geom)
            if not g.intersects(clip_box):
                continue
            props = feat.get("properties") or {}
            name = str(props.get("NAME") or props.get("name") or props.get("ADMIN") or "region")
            inter = g.intersection(clip_box)
            if not inter.is_empty:
                out.append((name, inter))
    return out


def draw_borders_supersampled(base_img: Image.Image, geoms_px: list[tuple[str, object]], pal: dict, supersample: int = 2,
                              border_scale: float = 1.0) -> Image.Image:
    """border_scale < 1 thins strokes for high-zoom (z7/z8/z9) plates so that, after the capped
    view upscale, the on-screen border stays near the measured GGT width (multi_plate.py)."""
    W, H = base_img.size
    sw, sh = W * supersample, H * supersample
    ov = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    def scaled_ring(coords):
        return [(x * supersample, y * supersample) for x, y in coords]

    for _, geom in geoms_px:
        polys = geom.geoms if isinstance(geom, MultiPolygon) else ([geom] if isinstance(geom, Polygon) else [])
        for pg in polys:
            ring = scaled_ring(pg.exterior.coords)
            if len(ring) >= 3:
                d.line(ring, fill=pal["border_outer"], width=max(2, int(round(3.6 * border_scale * supersample))), joint="curve")
                d.line(ring, fill=pal["border_inner"], width=max(1, int(round(1.5 * border_scale * supersample))), joint="curve")
            for ir in pg.interiors:
                iring = scaled_ring(ir.coords)
                if len(iring) >= 3:
                    d.line(iring, fill=pal["border_outer"], width=max(1, int(round(2.4 * border_scale * supersample))), joint="curve")

    ov_aa = ov.resize((W, H), resample=Image.Resampling.LANCZOS)
    return Image.alpha_composite(base_img.convert("RGBA"), ov_aa).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="levant_dem_z6")
    ap.add_argument("--bbox", nargs=4, type=float, default=[28.0, 27.0, 40.0, 38.0], help="lon0 lat0 lon1 lat1")
    ap.add_argument("--z", type=int, default=6)
    ap.add_argument("--palette", choices=sorted(PALETTES), default="modern_geo")
    ap.add_argument("--polygons", type=Path, default=DEFAULT_SHP)
    ap.add_argument("--simplify-px", type=float, default=0.6)
    ap.add_argument("--chaikin-iters", type=int, default=1)
    ap.add_argument("--out-dir", type=Path, default=DATA_DIR / "preprocessed_dem")
    ap.add_argument("--border-scale", type=float, default=1.0, help="outer border = 3.6px x scale at plate res")
    ap.add_argument("--save-comparison", action="store_true", help="Save raw-vs-smoothed side-by-side verification crop")
    ap.add_argument("--no-borders", action="store_true", help="Bake DEM hillshade only; render crisp vector borders in screen space")
    args = ap.parse_args()

    lon0, lat0, lon1, lat1 = args.bbox
    wp = 256 * (2 ** args.z)
    x0, x1 = (lon0 + 180.0) / 360.0 * wp, (lon1 + 180.0) / 360.0 * wp
    y0, y1 = lat_to_merc_y(lat1) * wp, lat_to_merc_y(lat0) * wp
    max_t = (2 ** args.z) - 1
    c0, c1 = max(0, int(x0 // 256)), min(max_t, int((x1 - 1e-6) // 256))
    r0, r1 = max(0, int(y0 // 256)), min(max_t, int((y1 - 1e-6) // 256))

    tiles_w, tiles_h = (c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256
    elev_canvas = np.zeros((tiles_h, tiles_w), dtype=np.float32)

    n_tiles = 0
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            rgb = fetch_terrarium_tile(args.z, col, row, CACHE_DEM)
            elev = decode_terrarium_m(rgb)
            px_x = (col - c0) * 256
            px_y = (row - r0) * 256
            elev_canvas[px_y:px_y + 256, px_x:px_x + 256] = elev
            n_tiles += 1

    bx0, by0 = int(round(x0 - c0 * 256)), int(round(y0 - r0 * 256))
    bx1, by1 = int(round(x1 - c0 * 256)), int(round(y1 - r0 * 256))
    elev_crop = elev_canvas[by0:by1, bx0:bx1]
    ox, oy = c0 * 256 + bx0, r0 * 256 + by0

    mid_lat = 0.5 * (lat0 + lat1)
    pixel_res_m = 156543.03392 * math.cos(math.radians(mid_lat)) / (2 ** args.z)
    hs = multi_hillshade(elev_crop, pixel_res_m=pixel_res_m, z_exag=2.6)
    hillshade_base = render_hypsometric_hillshade(elev_crop, hs, args.palette)

    # Load and project polygons into plate pixel coordinates
    raw_geoms = load_geoms_in_bbox(args.polygons, tuple(args.bbox))

    def to_px(lon, lat, z=None):
        px = (lon + 180.0) / 360.0 * wp - ox
        py = lat_to_merc_y(lat) * wp - oy
        return (px, py)

    raw_px = []
    smooth_px = []
    smooth_lonlat_features = []
    def to_lonlat(px, py, z=None):
        lon = (px + ox) / wp * 360.0 - 180.0
        n = math.pi - 2.0 * math.pi * ((py + oy) / wp)
        lat = math.degrees(math.atan(math.sinh(n)))
        return (lon, lat)

    for nm, g in raw_geoms:
        gp = shp_transform(to_px, g)
        if gp.is_empty:
            continue
        raw_px.append((nm, gp))
        gs = smooth_polygon_px(gp, simplify_px=args.simplify_px, chaikin_iters=args.chaikin_iters)
        smooth_px.append((nm, gs))
        gs_ll = shp_transform(to_lonlat, gs)
        smooth_lonlat_features.append({
            "type": "Feature",
            "properties": {"name": nm},
            "geometry": mapping(gs_ll),
        })

    pal = PALETTES[args.palette]
    if args.no_borders:
        baked = hillshade_base
    else:
        baked = draw_borders_supersampled(hillshade_base, smooth_px, pal=pal, supersample=2, border_scale=args.border_scale)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    plate_path = args.out_dir / f"{args.name}.jpg"
    baked.save(plate_path, quality=93)

    geojson_path = args.out_dir / f"{args.name}_smoothed_borders.geojson"
    geojson_path.write_text(json.dumps({"type": "FeatureCollection", "features": smooth_lonlat_features}), encoding="utf-8")

    meta_path = args.out_dir / f"{args.name}.json"
    meta_doc = {
        "name": args.name,
        "z": args.z,
        "bbox": list(args.bbox),
        "palette": args.palette,
        "file": str(plate_path),
        "smoothed_borders_geojson": str(geojson_path),
        "wp": wp,
        "ox": ox,
        "oy": oy,
        "w": baked.width,
        "h": baked.height,
        "tiles_fetched": n_tiles,
        "polygons_processed": len(smooth_px),
        "simplify_px": args.simplify_px,
        "chaikin_iters": args.chaikin_iters,
        "borders_baked": not args.no_borders,
        "border_scale": 0.0 if args.no_borders else args.border_scale,
        "outer_border_px_at_plate": 0.0 if args.no_borders else round(3.6 * args.border_scale, 3),
        "dem_source": "AWS Mapzen Terrarium (SRTM + ETOPO1 + ArcticDEM)",
        "borders_source": str(args.polygons),
    }
    meta_path.write_text(json.dumps(meta_doc, indent=2), encoding="utf-8")

    if args.save_comparison:
        # Left: flat 2D land/sea + unsmoothed 1x jagged borders; Right: DEM hillshade + Chaikin 2x AA borders
        flat = np.zeros((*elev_crop.shape, 3), dtype=np.uint8)
        flat[elev_crop < 0] = pal["sea_deep"].astype(np.uint8)
        flat[elev_crop >= 0] = pal["land_low"].astype(np.uint8)
        flat_im = Image.fromarray(flat, mode="RGB")
        # Draw raw unsmoothed 1x borders (demonstrating jagged stair-steps)
        raw_ov = flat_im.copy()
        d = ImageDraw.Draw(raw_ov)
        for _, gp in raw_px:
            polys = gp.geoms if isinstance(gp, MultiPolygon) else ([gp] if isinstance(gp, Polygon) else [])
            for pg in polys:
                d.line(list(pg.exterior.coords), fill=(250, 245, 224), width=2)
        W, H = baked.size
        sheet = Image.new("RGB", (W * 2 + 12, H + 44), (16, 16, 18))
        sheet.paste(raw_ov, (0, 44))
        sheet.paste(baked, (W + 12, 44))
        sd = ImageDraw.Draw(sheet)
        sd.text((12, 12), "BEFORE: Flat 2D + Unsmoothed 1x Borders", fill=(235, 220, 195))
        sd.text((W + 24, 12), "AFTER: Terrarium DEM Hillshade + Chaikin 2x AA Borders", fill=(160, 240, 190))
        cmp_path = args.out_dir / f"{args.name}_before_after.png"
        sheet.save(cmp_path)
        print(f"Saved comparison sheet: {cmp_path}")

    print(f"Prepared {args.name}: {baked.size} ({n_tiles} Terrarium tiles, {len(smooth_px)} polygons) -> {plate_path}")


if __name__ == "__main__":
    main()
