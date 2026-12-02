#!/usr/bin/env python3
"""Regional plate ladder: z6/z7/z8 step-and-repeat tiles built inside a pixel budget.

Why tiles
  One plate per region cannot resolve a wide shot *and* the tight shot that follows it.
  At z8 (182 px/deg) the Red Sea region plus a full view margin is ~25 Mpx, which this host
  cannot shade (a 28 Mpx build is OOM-killed); a single z7 plate resolves a 5.8 deg view at
  2.06x, over the 1.6x cap. So the ladder is stepped: one z6 plate over the whole region, one
  z7 plate over region + margin, and z8 tiles whose spacing is smaller than the tight view,
  so every camera position is covered by at least one plate at every zoom.

Geometry
  Plate pixels are Web Mercator pixels, so a latitude box of N degrees is *taller* at high
  latitude than at the equator. Every box here is sized from its true pixel size
  (width x mercator height), never from latitude degrees alone - a 40-80 N box that "looks"
  like 9 Mpx in degrees is 20 Mpx on the raster and was the baltic build that died.
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import multi_plate as MP  # noqa: E402
import prep_terrain_borders as PTB  # noqa: E402

# Largest plate this host shades without being OOM-killed (12.8 Mpx peaks near the 3 GB limit
# and can fail; 9.5 Mpx stays around 1.4 GB).
PLATE_PX_BUDGET = 9_500_000
# Frame is portrait 1080x1920: a plate is built 1:1.78 (w:h) so one tile matches one view.
PLATE_ASPECT_H = 1920.0 / 1080.0
# Wide shots reach this many degrees across; a camera can sit that far outside the region bbox.
VIEW_MARGIN_LON = 3.0
VIEW_MARGIN_LAT = 5.0
# The z7 rung serves mid spans (12-16 deg across = up to 28 deg tall), so it needs a taller box
# than the z8 tiles: a 14 deg view whose bottom edge fell below the z7 box left the run on z6
# at 1.67x - the only G2 warning left after tiling.
Z7_MARGIN_LON = 3.0
Z7_MARGIN_LAT = 14.0
# The z8 rung covers views up to this many degrees across. The z7 cap sits at span 7.42 deg
# (1080/7.42/91 = 1.60x, exactly the cap), so a 7.5 deg view must still find a z8 tile or the
# check lands on the cap's edge - coverage is planned to 8.0 deg for that margin.
MAX_Z8_SPAN = 8.0
# Distance between z8 tile centres as a fraction of tile size: < 1 so neighbours overlap by
# more than the narrowest view that needs z8 (5.5 deg across, 9.8 deg tall).
TILE_STRIDE = 0.55


def _wp(z: int) -> float:
    return 256.0 * (2 ** z)


def plate_cache_id(kind: str, z: int, bbox: list[float]) -> str:
    """Short id of a plate's geometry *and* the baked basemap version.

    The version is part of the hash so a directory full of DEM-hillshade plates is not
    picked up after the look changes to satellite + calm ocean. ``kind`` keeps a world
    plate from colliding with a regional plate that happens to share z and bbox.
    """
    payload = [PTB.BASEMAP_VERSION, str(kind), int(z), [round(float(v), 4) for v in bbox]]
    return hashlib.sha1(json.dumps(payload).encode()).hexdigest()[:6]


def plate_meta_current(path: Path) -> bool:
    """True only for a finished satellite plate of this basemap version.

    A DEM fallback written when imagery could not be fetched is usable for that render,
    but it is not a cache hit: the next run retries the tiles. Stale hillshade JSON
    (no ``basemap_version``, or a different ocean mode) is not a hit either.
    """
    path = Path(path)
    if not path.is_file():
        return False
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return False
    if not isinstance(doc, dict):
        return False
    if doc.get("basemap_version") != PTB.BASEMAP_VERSION:
        return False
    if doc.get("ocean_mode") != "calm_editorial":
        return False
    if doc.get("basemap_mode") != "satellite":
        return False
    jpg = Path(str(doc.get("file") or ""))
    try:
        return jpg.is_file() and jpg.stat().st_size > 500
    except OSError:
        return False


def _merc_span(lat0: float, lat1: float) -> float:
    return MP.lat_to_merc_y(lat0) - MP.lat_to_merc_y(lat1)


def _lat_at(merc: float) -> float:
    return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * merc))))


def box_px(box: list[float], z: int) -> tuple[float, float]:
    """(width_px, height_px) of a lon/lat box on the zoom-z raster."""
    w = (box[2] - box[0]) * MP.px_per_deg(z)
    h = _merc_span(box[1], box[3]) * _wp(z)
    return w, h


def _fit_box(box: list[float], z: int, budget: float) -> list[float]:
    """Shrink a box around its centre (in mercator space) until it fits the pixel budget."""
    b = list(box)
    while box_px(b, z)[0] * box_px(b, z)[1] > budget:
        mcx = 0.5 * (b[0] + b[2])
        my_lo = min(MP.lat_to_merc_y(b[1]), MP.lat_to_merc_y(b[3]))
        my_hi = max(MP.lat_to_merc_y(b[1]), MP.lat_to_merc_y(b[3]))
        mcy = 0.5 * (my_lo + my_hi)
        hy = 0.5 * (my_hi - my_lo) * 0.94
        hx = 0.5 * (b[2] - b[0]) * 0.94
        b = [mcx - hx, _lat_at(mcy + hy), mcx + hx, _lat_at(mcy - hy)]
    return b


def need_box(samples: list[tuple[float, float, float]], max_span: float = MAX_Z8_SPAN,
             min_pad: float = 1.0) -> list[float]:
    """Smallest lon/lat box that holds every view which still needs z8.

    `samples` are (lon, lat, span_deg) camera samples. Spans above `max_span` resolve on the
    z7 rung at <=1.6x, so only the tighter part of the plan has to be tiled at z8 - that is
    what keeps the baltic ladder at 6 tiles instead of 16.
    """
    xs: list[float] = []
    ys: list[float] = []
    for lon, lat, span in samples:
        if span > max_span:
            continue
        hw = max(min_pad, span * 0.5 * 1.05)
        hh = hw / (1080.0 / 1920.0)
        xs += [lon - hw, lon + hw]
        ys += [lat - hh, lat + hh]
    if not xs:
        return []
    return [min(xs), min(ys), max(xs), max(ys)]


def plan_ladder(region: dict, budget: float = PLATE_PX_BUDGET,
                fine_box: list[float] | None = None,
                mid_box: list[float] | None = None) -> list[dict]:
    """Plate boxes for one region: z6 cover, z7 cover, z8 tiles. World fallback is separate.

    `fine_box` (from need_box) limits where z8 tiles are built; without it the tiles cover the
    region plus a full view margin.
    """
    lon0, lat0, lon1, lat1 = region["bbox"]
    cx, cy = 0.5 * (lon0 + lon1), 0.5 * (lat0 + lat1)
    plans: list[dict] = []

    def add(name: str, z: int, box: list[float]) -> None:
        # The name carries a hash of the box: a plate cached from an older geometry (budget or
        # margin change) must never be picked up for a new box just because the name matches.
        bbox = [round(box[0], 4), round(box[1], 4), round(box[2], 4), round(box[3], 4)]
        h = plate_cache_id("plate", z, bbox)
        plans.append({"name": f"{name}_{h}", "z": z, "bbox": bbox})

    # z6: the whole region plus a full wide view. Cheap on the shared ladder, used as the
    # wide/mid fallback and as the crossfade partner of z7.
    hw6 = (lon1 - lon0) / 2.0 + 10.0
    ppd6 = MP.px_per_deg(6)
    hpx6 = 2.0 * hw6 * ppd6 * PLATE_ASPECT_H
    hmy6 = hpx6 / 2.0 / _wp(6)
    z6 = [cx - hw6, _lat_at(MP.lat_to_merc_y(cy) + hmy6), cx + hw6, _lat_at(MP.lat_to_merc_y(cy) - hmy6)]
    z6[1], z6[3] = max(-82.0, z6[1]), min(82.0, z6[3])
    add(f"{region['name']}_z6", 6, _fit_box(z6, 6, budget))

    # z7: the mid rung. It has to hold every view too wide for the z8 tiles and too tight for
    # z6 (7.4-14.8 deg across = up to 26 deg tall), so it is sized from `mid_box` (the union of
    # those views) when the caller knows its camera plans, and from region + margin otherwise.
    # Shrinking a region+14 deg box to the budget left the baltic z7 a pixel short of a 12.2 deg
    # view's bottom edge, which fell back to z6 at 1.94x on four cases.
    if mid_box:
        z7 = [mid_box[0] - 1.5, mid_box[1] - 2.0, mid_box[2] + 1.5, mid_box[3] + 2.0]
    else:
        z7 = [lon0 - Z7_MARGIN_LON, lat0 - Z7_MARGIN_LAT, lon1 + Z7_MARGIN_LON, lat1 + Z7_MARGIN_LAT]
    add(f"{region['name']}_z7", 7, _fit_box(z7, 7, budget))

    # z8: tiles over the tight-view coverage box, centres stepped closer than the tight view so
    # every camera position is covered at full resolution.
    if fine_box:
        ex0, ex1 = fine_box[0], fine_box[2]
    else:
        ex0, ex1 = lon0 - VIEW_MARGIN_LON, lon1 + VIEW_MARGIN_LON
    # mercator y grows southward: north edge is the smaller value
    fy0, fy1 = (fine_box[1], fine_box[3]) if fine_box else (lat0 - VIEW_MARGIN_LAT, lat1 + VIEW_MARGIN_LAT)
    my_a = MP.lat_to_merc_y(max(-82.0, min(fy0, fy1)))
    my_b = MP.lat_to_merc_y(min(82.0, max(fy0, fy1)))
    emy0, emy1 = min(my_a, my_b), max(my_a, my_b)   # north edge first (mercator grows south)
    w8 = math.sqrt(budget / PLATE_ASPECT_H)                 # px (width)
    hw8 = w8 / 2.0 / MP.px_per_deg(8)                       # deg (half width)
    hmy8 = (w8 * PLATE_ASPECT_H) / 2.0 / _wp(8)             # mercator (half height)
    for k, box in enumerate(_tiles(ex0, emy0, ex1, emy1, hw8, hmy8, TILE_STRIDE)):
        add(f"{region['name']}_z8t{k}", 8, box)
    return plans


def _tiles(lon0: float, my0: float, lon1: float, my1: float,
           hw: float, hmy: float, stride: float) -> list[list[float]]:
    """Cover a lon / mercator-lat box with 2hw x 2hmy tiles stepped by `stride` of their size."""
    sx, sy = 2.0 * hw * stride, 2.0 * hmy * stride
    nlon = max(1, int(math.ceil(max(0.0, (lon1 - lon0) - 2.0 * hw) / sx)) + 1)
    nlat = max(1, int(math.ceil(max(0.0, (my1 - my0) - 2.0 * hmy) / sy)) + 1)
    out = []
    for i in range(nlon):
        fx = 0.0 if nlon == 1 else i / (nlon - 1)
        cx = (lon0 + hw) + fx * max(0.0, (lon1 - hw) - (lon0 + hw))
        for j in range(nlat):
            fy = 0.0 if nlat == 1 else j / (nlat - 1)
            my = (my0 + hmy) + fy * max(0.0, (my1 - hmy) - (my0 + hmy))
            out.append([cx - hw, _lat_at(my + hmy), cx + hw, _lat_at(my - hmy)])  # [lon0, south, lon1, north]
    return out


def ensure_world(out_dir: Path, palette: str = "modern_geo", z: int = 3,
                 log=None) -> list[Path]:
    """The single global plate every ladder falls back to (z3 world, ~2 Mpx)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bbox = [-180.0, -82.0, 180.0, 82.0]
    h = plate_cache_id("world", z, bbox)
    name = f"world_z{z}_{h}"
    dest = out_dir / f"{name}.json"
    if not plate_meta_current(dest):
        if log:
            log(f"  [plate] {name} z{z}")
        cmd = [sys.executable, str(HERE / "prep_terrain_borders.py"), "--name", name,
               "--bbox", *[str(v) for v in bbox], "--z", str(z), "--palette", palette,
               "--basemap", "satellite",
               "--out-dir", str(out_dir), "--no-borders", "--simplify-px", "0.6",
               "--chaikin-iters", "3"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        if r.returncode != 0 or not dest.is_file():
            tail = (r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or ["?"])[-1]
            if log:
                log(f"  ! plate {name} failed: {tail}")
            return []
    return [dest]


def ensure_ladder(region: dict, out_dir: Path, palette: str = "modern_geo",
                  budget: float = PLATE_PX_BUDGET, log=None,
                  fine_box: list[float] | None = None,
                  mid_box: list[float] | None = None) -> list[Path]:
    """Build (or reuse) every plate of the region ladder. Returns the json paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    js: list[Path] = []
    for p in plan_ladder(region, budget, fine_box, mid_box):
        dest = out_dir / f"{p['name']}.json"
        if not plate_meta_current(dest):
            if log:
                log(f"  [plate] {p['name']} z{p['z']} {p['bbox']}")
            cmd = [sys.executable, str(HERE / "prep_terrain_borders.py"), "--name", p["name"],
                   "--bbox", *[str(v) for v in p["bbox"]], "--z", str(p["z"]),
                   "--palette", palette, "--basemap", "satellite",
                   "--out-dir", str(out_dir), "--no-borders",
                   "--simplify-px", "0.6", "--chaikin-iters", "3"]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
            if r.returncode != 0 or not dest.is_file():
                tail = (r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or ["?"])[-1]
                if log:
                    log(f"  ! plate {p['name']} failed: {tail}")
                continue
        js.append(dest)
    return js


def main(argv=None) -> int:
    import argparse
    import json

    ap = argparse.ArgumentParser(description="Build the z6/z7/z8 plate ladder for a region bbox.")
    ap.add_argument("--name", required=True)
    ap.add_argument("--bbox", nargs=4, type=float, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--palette", default="modern_geo")
    ap.add_argument("--budget", type=float, default=PLATE_PX_BUDGET)
    ap.add_argument("--plan-only", action="store_true")
    args = ap.parse_args(argv)
    region = {"name": args.name, "bbox": args.bbox}
    plan = plan_ladder(region, args.budget)
    if args.plan_only:
        for p in plan:
            w, h = box_px(p["bbox"], p["z"])
            p["px"] = [int(w), int(h)]
            p["mpx"] = round(w * h / 1e6, 1)
        print(json.dumps(plan, indent=1))
        return 0
    js = ensure_ladder(region, args.out_dir, args.palette, args.budget, log=print)
    print(json.dumps([str(p) for p in js], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
