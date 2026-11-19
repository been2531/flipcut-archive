#!/usr/bin/env python3
"""Bake high-resolution regional base-map plates for the UK v2 test.

The first pass had one 4096 px world equirect plate, upscaled to 8192 and
unsharpened per frame. A 1080x1920 frame at hd=13° needs ~250 merc-px/deg, which
that plate delivered at 11 px/deg — a 20x upsample, and the reason every still
read as mush next to the reference (1080p satellite).

This bakes three nested plates from NASA GIBS WMTS (EPSG:3857), public domain:

  uk_close  z8  lon -15..5  lat 46..62   ~300 px/deg-lat at 54°N
  uk_mid    z7  lon -24..10 lat 38..66
  uk_wide   z6  lon -40..20 lat 25..75   (covers the hd 46° hook)

`plate.py` picks the finest plate that fully covers the camera rect, so the
frame is served at (or near) its native pixel rate instead of interpolating one
world plate. A land/sea mask is baked beside each plate from the same Natural
Earth 10m admin-0 polygons the overlays use, so the grade's coast and the drawn
coastline agree.

Usage:  python3 prep_plates.py [--force] [name ...]
"""
from __future__ import annotations

import io
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
ARCH = ROOT.parent                     # ggt_template/
OUT = ARCH / "assets" / "basemaps"
TILES = ROOT / "cache" / "gibs"
GIBS = ("https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{layer}/default/"
        "{time}/{tms}/{z}/{row}/{col}.jpeg")
# Sentinel-2 cloudless (EOX) is ~10 m/px over land and resolves the jungle, river
# and ridge texture the NASA Blue Marble mosaic smears at hd < 10 deg. Same
# EPSG:3857 matrix, so it drops into the same georeference.
EOX = "https://tiles.maps.eox.at/wmts/1.0.0/{layer}/default/g/{z}/{row}/{col}.jpg"
# Esri World Imagery is a daylight aerial (the Sentinel-2 cloudless mosaic is
# nearly black at 60 N). Same XYZ row/col order as the other sources.
ESRI = ("https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Imagery/MapServer/tile/{z}/{row}/{col}")
LAYER = "BlueMarble_ShadedRelief_Bathymetry"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths as _apaths  # noqa: E402
NE_ADM0 = str(_apaths.ne_shp())

SPECS = [
    dict(name="uk_close", z=8, bbox=(-15.0, 46.0, 5.0, 62.0)),
    dict(name="uk_mid", z=7, bbox=(-24.0, 38.0, 10.0, 66.0)),
    dict(name="uk_wide", z=6, bbox=(-40.0, 25.0, 20.0, 75.0)),
    # 2026-11-17: the Darien Gap reference is a different scale regime from the
    # UK episode — it opens on the whole 126-degree Americas and dives to a
    # 0.5-degree jungle frame, so the plate stack has to reach both ends.
    dict(name="darien_close", z=8, bbox=(-87.0, 3.0, -73.0, 14.0)),
    dict(name="darien_mid", z=7, bbox=(-100.0, -10.0, -55.0, 28.0)),
    dict(name="darien_wide", z=5, bbox=(-170.0, -60.0, -20.0, 75.0)),
    # the widest frame of this episode holds ~116 deg of longitude at the
    # reference's x-scale, so z5 cannot cover it from any centre: z4 (11.4
    # px/deg, which is all a 116 deg frame needs) over the whole hemisphere
    dict(name="darien_globe", z=4, bbox=(-179.0, -62.0, -10.0, 78.0)),
    # 2026-11-17 (13차): a full-world z4 plate. `darien_globe` is a *crop* of the
    # z4 world (-179..-10), so any frame whose west edge passes the antimeridian
    # (Darien 1.5-2.0 s, 3.1-3.3 s: the Alaska->Panama pull-out) had no data at
    # all and `_carrier` filled it with flat (8,48,66) — a 4-12 % blank band on
    # the left edge that reads as "the map is empty". With the whole world in one
    # plate (bbox -180..180) the sampler can wrap x by wp and every frame has
    # ground truth, including +174..180.
    # 2026-11-18: -80..80 left the top of a 72 N frame (greenland 13.7-15.0 s,
    # hd 24 centred on -60/72: the frame reaches 84 N) with 2.3-4 % flat pad.
    # The world plate now runs to the projection's own limit (+-85), so no
    # frame that `pick()` can hand to it needs pad fill at all.
    dict(name="world_z4", z=4, bbox=(-180.0, -85.0, 180.0, 85.0), wrap=True),
    dict(name="darien_s2_hi", z=10, bbox=(-80.4, 6.4, -75.6, 10.2), src="eox",
         layer="s2cloudless-2020_3857", fill_from="darien_close"),
    dict(name="darien_s2_mid", z=9, bbox=(-85.0, 4.0, -73.0, 13.0), src="eox",
         layer="s2cloudless-2020_3857"),
    # Hispaniola close-up (Louisiana 34–38 s). z4 world is ~11 px/deg and turns
    # the island to mush; z8 is ~180 px/deg, enough for a 6° frame.
    # Wide enough that a frame of the whole island (hd ~8) still sits inside
    # the plate, so the sugar beat is satellite rather than the world mosaic.
    dict(name="hispaniola", z=8, bbox=(-78.0, 14.0, -64.0, 24.0)),
    # Sentinel-2 land over the same island. Blue Marble stops at z8 (~190 px/deg);
    # this is the close satellite the sugar-plantation beat sits on. Sea is filled
    # from the Blue Marble plate (EOX has no ocean).
    dict(name="hispaniola_s2", z=11, bbox=(-73.2, 18.0, -71.4, 19.9), src="eox",
         layer="s2cloudless-2020_3857", fill_from="hispaniola"),
    # 2026-11-17 border remakes: Scandinavia + the island of Cyprus need their
    # own plates. world_z4 is ~11 px/deg, which turns a Baltic or Levant hold
    # into mush. These stay inside the same GIBS / EOX sources as the rest.
    dict(name="europe_north_z6", z=6, bbox=(-8.0, 34.0, 42.0, 71.5)),
    dict(name="baltic_z8", z=8, bbox=(12.0, 56.0, 30.0, 66.0)),
    # Blue Marble on GIBS stops at z8 (a z10 request is HTTP 400). Sentinel-2
    # carries the Åland close-up; empty sea tiles are filled from baltic_z8.
    dict(name="aland_z10", z=10, bbox=(18.4, 59.6, 20.4, 60.9), src="eox",
         layer="s2cloudless-2020_3857", fill_from="baltic_z8"),
    dict(name="eastmed_z6", z=6, bbox=(20.0, 31.0, 42.0, 40.5)),
    dict(name="cyprus_z8", z=8, bbox=(31.6, 34.2, 35.0, 36.0)),
    dict(name="cyprus_z10", z=10, bbox=(32.4, 34.5, 34.4, 35.7), src="eox",
         layer="s2cloudless-2020_3857", fill_from="cyprus_z8"),
    # Märket is a 300 m skerry. z8 is a smear; Sentinel-2 z15 resolves the rock.
    # grade "photo" tells the compositor not to repaint it as teal sea.
    dict(name="market_z15", z=15, bbox=(19.108, 60.286, 19.162, 60.318), src="eox",
         layer="s2cloudless-2020_3857", grade="photo"),
    # Daylight aerial of the same skerry. z16 Esri World Imagery resolves the
    # lighthouse and the painted border; grade "photo" keeps the colours.
    dict(name="market_day", z=16, bbox=(19.100, 60.284, 19.160, 60.318),
         src="esri", grade="photo"),
    # Eastern North America. world_z4 is 11 px/deg, so a Great Lakes frame at
    # hd 8 was a 6x upsample. These two sit under the Canada-invasion remake
    # and any later story in the same theatre.
    dict(name="na_east_wide", z=6, bbox=(-102.0, 28.0, -60.0, 54.0)),
    dict(name="na_east", z=7, bbox=(-90.0, 38.0, -68.0, 49.0)),
    # Continental views. world_z4 is 11 px/deg, so a frame wider than the
    # regional plates used to fall back to mush. These two cover the opener.
    dict(name="eu_wide", z=6, bbox=(-28.0, 30.0, 30.0, 66.0)),
    dict(name="na_continent", z=6, bbox=(-135.0, 12.0, -55.0, 72.0)),
    # Strait and Orkney close-ups. uk_wide / uk_close leave Gibraltar and the
    # Westray hop as a handful of pixels, so a ship or a 3 km flight has nothing
    # to sit on. GIBS Blue Marble stops at z8; the tighter plates are Sentinel-2
    # with sea filled from the GIBS plate underneath.
    dict(name="gib_strait", z=8, bbox=(-8.4, 34.6, -3.6, 37.8)),
    dict(name="gib_rock", z=12, bbox=(-5.72, 35.94, -5.02, 36.36), src="eox",
         layer="s2cloudless-2020_3857", fill_from="gib_strait"),
    dict(name="orkney_hop", z=12, bbox=(-3.18, 59.16, -2.68, 59.52), src="eox",
         layer="s2cloudless-2020_3857", fill_from="uk_close"),
    # Chile's narrow waist and the Australian continent were being served by
    # world_z4 (11 px/deg). These sit under the camera when it is inside them.
    dict(name="chile_waist", z=8, bbox=(-75.2, -36.2, -68.8, -28.2), src="eox",
         layer="s2cloudless-2020_3857", fill_from="world_z4"),
    dict(name="australia_z6", z=6, bbox=(110.0, -44.0, 154.0, -10.0)),
    dict(name="australia_fence", z=9, bbox=(145.2, -27.6, 152.2, -25.4), src="eox",
         layer="s2cloudless-2020_3857", fill_from="australia_z6"),
    # 2026-11-18 (loupe): the dingo loupe is a 734 px disc over 0.043 deg of
    # outback, so its native rate is ~17,000 px/deg and the z9 fence plate had to
    # be upscaled ~2x before the glass even got its pixels. Sentinel-2 cloudless
    # at z14 (~11,600 px/deg) over the loupe's own corner of the fence brings it
    # to 1.45x — the first plate in the stack that can serve a lens disc.
    dict(name="australia_fence_s2", z=14, bbox=(145.45, -27.35, 145.65, -27.05), src="eox",
         layer="s2cloudless-2020_3857", fill_from="australia_fence"),
    # 2026-11-18 (France-Brazil border): the metropolitan comparison needs France
    # and its neighbours at a frame-filling rate. eu_wide is z6 (45 px/deg), which
    # is a 4-7x upsample for a hd 5-8 frame over the Pyrenees or the Alps; this
    # z8 plate (182 px/deg) covers France, Belgium, Switzerland, the Spanish and
    # Italian edges of the same frame.
    dict(name="eu_west_z8", z=8, bbox=(-9.0, 42.0, 9.0, 52.5)),
    # The other end of the story: French Guiana and Amapá. z6/z7 over the Guiana
    # Shield is a smear that hides both the river and the forest edge.
    dict(name="guiana_mid_z7", z=7, bbox=(-59.0, -1.0, -47.0, 9.0)),
    dict(name="france_guiana_z8", z=8, bbox=(-56.0, 1.5, -50.0, 7.0)),
    # Blue Marble over the Guiana Shield is one flat green: the Oyapock — the line
    # the episode is about — is invisible in it. Sentinel-2 z10 (728 px/deg) draws
    # the river and the forest edge; the Atlantic is filled from the z8 plate.
    dict(name="guiana_s2_z10", z=10, bbox=(-55.0, 2.0, -50.5, 6.5), src="eox",
         layer="s2cloudless-2020_3857", fill_from="france_guiana_z8"),
    # Kourou: the spaceport sits on a 1 degree spit, so it needs a close plate;
    # Sentinel-2 carries the land, the Atlantic comes from the z8 plate.
    dict(name="kourou_z12", z=12, bbox=(-53.35, 4.45, -52.10, 5.85), src="eox",
         layer="s2cloudless-2020_3857", fill_from="france_guiana_z8"),
    # The twin towns at the only bridge (Oiapoque / Saint-Georges).
    dict(name="oyapock_z12", z=12, bbox=(-52.10, 3.55, -51.60, 4.30), src="eox",
         layer="s2cloudless-2020_3857", fill_from="france_guiana_z8"),
    # 2026-11-19 (france_brazil 48-51 s strip): every one of those plates is
    # larger than ONE shot, not than the beat. `oyapock_z12` is 0.5 x 0.75 deg, so
    # the 1.15 deg frame of the bridge beat could not fit on it and `plate.pick`
    # fell all the way to the z10 mosaic — a 3.4x upscale of the frame that the
    # beat is about (the flat olive plate in the strip). Each plate below is cut
    # to the shots it has to carry, at the native rate of that shot.
    #
    # the bridge beat: 0.65 x 1.16 deg frame, two towns 5 km apart
    dict(name="oyapock_z12w", z=12, bbox=(-52.55, 3.15, -51.25, 4.65), src="eox",
         layer="s2cloudless-2020_3857", fill_from="france_guiana_z8"),
    # Kourou / the spaceport: 1.9 x 3.4 deg frame around a 1 deg spit (the
    # 55.5-58.5 s frame reaches 54.2 W, so the plate does too)
    dict(name="kourou_z10", z=10, bbox=(-54.5, 3.1, -51.70, 6.9), src="eox",
         layer="s2cloudless-2020_3857", fill_from="france_guiana_z8"),
    # the river / watershed beats: 4.9-5.4 x 8.6-9.5 deg of Guiana Shield. The
    # bbox is the union of those frames with the plate's own PAD (4 px) to
    # spare: at 6.0 x 10.0 the 33.0 s frame's east edge (50.51 W) landed 1.8 px
    # outside and the shot fell back to the z7 plate a whole zoom coarser.
    dict(name="guiana_z8w", z=8, bbox=(-56.5, -2.2, -49.4, 9.0), src="eox",
         layer="s2cloudless-2020_3857", fill_from="guiana_mid_z7"),
    # the 427/303 km close-ups and the Oyapock mouth: 2.6 x 4.6-5.8 deg frames
    dict(name="guiana_z9w", z=9, bbox=(-55.6, 0.9, -50.3, 7.1), src="eox",
         layer="s2cloudless-2020_3857", fill_from="guiana_mid_z7"),
    # the 1900 beat and the 52-56 s wide shot: 8.5 x 15 deg
    dict(name="guiana_z7w", z=7, bbox=(-59.5, -8.0, -46.0, 13.0)),
    # the hd 40-46 deg hook: Europe from Ireland to the Oder, Norway to Morocco.
    # eu_wide (z6, -28..30) cannot hold a 46 deg frame and the hook was served by
    # world_z4 at 11 px/deg (a 4x upsample of the whole opening).
    dict(name="europe_z6w", z=6, bbox=(-26.0, 18.0, 40.0, 73.0)),
    # the Atlantic crossing (20.5-23 s, hd 40-64 deg) and the "not in Europe"
    # pull-out (16-19.5 s, hd 64): world_z4 is 11 px/deg there, a 3x upsample
    dict(name="atlantic_south_z6", z=6, bbox=(-62.0, -8.0, -26.0, 36.0)),
    dict(name="eu_atlantic_z5", z=5, bbox=(-30.0, 2.0, 30.0, 70.0)),
    # France + Spain + Belgium + Switzerland at 6-13 deg: eu_west_z8 stops at
    # 42 N, so every Pyrenees frame fell back to the z6 continent plate
    dict(name="eu_west_z8w", z=8, bbox=(-11.0, 36.0, 13.0, 54.5)),
]


def _f(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def fetch(z, row, col, tries=4, layer=None, src="gibs"):
    layer = layer or LAYER
    p = TILES / f"{layer}_{z}_{row}_{col}.jpg"
    if p.is_file() and p.stat().st_size > 1200:
        return Image.open(p).convert("RGB")
    if src == "eox":
        url = EOX.format(layer=layer, z=z, row=row, col=col)
    elif src == "esri":
        url = ESRI.format(z=z, row=row, col=col)
    else:
        url = GIBS.format(layer=layer, time="default",
                      # the layer's matrix set is always Level8; asking for
                      # LevelZ on a z<8 tile is a 400 even though the tile exists
                      tms="GoogleMapsCompatible_Level8", z=z, row=row, col=col)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                b = r.read()
            if len(b) < 300:
                raise RuntimeError(f"short tile {len(b)}")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b)
            return Image.open(io.BytesIO(b)).convert("RGB")
        except Exception as e:                                    # noqa: BLE001
            last = e
            time.sleep(0.6 * (i + 1))
    raise RuntimeError(f"tile {z}/{row}/{col} failed: {last}")


def bake(spec):
    z, (lon0, lat0, lon1, lat1) = spec["z"], spec["bbox"]
    wp = 256 * (2 ** z)
    x0, x1 = (lon0 + 180) / 360 * wp, (lon1 + 180) / 360 * wp
    y0, y1 = _f(lat1) * wp, _f(lat0) * wp            # y down: north first
    c0, c1 = int(x0 // 256), int((x1 - 1) // 256)
    r0, r1 = int(y0 // 256), int((y1 - 1) // 256)
    W = (c1 - c0 + 1) * 256
    H = (r1 - r0 + 1) * 256
    canvas = Image.new("RGB", (W, H), (8, 48, 66))
    n = 0
    t0 = time.time()
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            canvas.paste(fetch(z, row, col, layer=spec.get("layer"),
                               src=spec.get("src", "gibs")),
                         ((col - c0) * 256, (row - r0) * 256))
            n += 1
            if n % 40 == 0:
                print(f"  {spec['name']} {n} tiles {time.time() - t0:.0f}s", flush=True)
    bx0 = int(round(x0 - c0 * 256))
    by0 = int(round(y0 - r0 * 256))
    bx1 = int(round(x1 - c0 * 256))
    by1 = int(round(y1 - r0 * 256))
    plate = canvas.crop((bx0, by0, bx1, by1))
    # exact georeference of the cropped plate, in world px at this zoom
    ox, oy = c0 * 256 + bx0, r0 * 256 + by0
    if spec.get("fill_from"):
        plate = fill_blank(spec, plate, ox, oy, wp)
    OUT.mkdir(parents=True, exist_ok=True)
    plate.save(OUT / f"{spec['name']}.jpg", quality=93)
    mask = land_mask(spec, plate.size, ox, oy, wp)
    mask.save(OUT / f"{spec['name']}_land.png")
    doc = dict(spec, file=str(OUT / f"{spec['name']}.jpg"),
               land_mask=str(OUT / f"{spec['name']}_land.png"),
               wp=wp, ox=ox, oy=oy, w=plate.width, h=plate.height,
               ppd_lat=wp / 360.0 / max(0.08, math.cos(math.radians((lat0 + lat1) / 2))),
               layer=spec.get("layer") or LAYER,
               source=spec.get("src", "gibs"),
               licence=({"eox": "Sentinel-2 cloudless by EOX (CC BY 4.0)",
                         "esri": "Esri World Imagery (daylight aerial)"}.get(
                            spec.get("src"),
                            "Public domain (NASA Blue Marble Shaded Relief + Bathymetry, via NASA GIBS)")),
               endpoint=({"eox": "https://tiles.maps.eox.at/wmts/1.0.0/",
                          "esri": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/"}.get(
                            spec.get("src"),
                            "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/")),
               coast="Natural Earth 10m admin-0 (public domain)")
    print(f"  {spec['name']}: {plate.size} {n} tiles -> {doc['file']}")
    return doc


def land_mask(spec, size, ox, oy, wp):
    """Land/sea mask rasterised from NE 10m admin-0 in this plate's own px."""
    import shapefile
    from shapely.geometry import shape
    lon0, lat0, lon1, lat1 = spec["bbox"]
    im = Image.new("L", size, 0)
    d = ImageDraw.Draw(im)
    r = shapefile.Reader(NE_ADM0)
    for shp in r.iterShapes():
        s = shp.__geo_interface__
        xs = [p[0] for p in s["coordinates"][0]] if s["type"] == "Polygon" else None
        if xs is not None and (max(xs) < lon0 - 2 or min(xs) > lon1 + 2):
            continue
        g = shape(s)
        polys = [g] if g.geom_type == "Polygon" else list(getattr(g, "geoms", []))
        for p in polys:
            if p.geom_type != "Polygon":
                continue
            minx, miny, maxx, maxy = p.bounds
            if maxx < lon0 - 1 or minx > lon1 + 1 or maxy < lat0 - 1 or miny > lat1 + 1:
                continue
            ext = [((x + 180) / 360 * wp - ox, _f(y) * wp - oy) for x, y in p.exterior.coords]
            d.polygon(ext, fill=255)
            for ring in p.interiors:
                d.polygon([((x + 180) / 360 * wp - ox, _f(y) * wp - oy) for x, y in ring.coords], fill=0)
    return im


def fill_blank(spec, plate, ox, oy, wp):
    """Replace the EOX "no data" colour with the matching pixels of another plate.

    Sentinel-2 cloudless has no ocean: it returns one flat navy (19,33,59) tile.
    Left as is, every sea area in a close frame becomes a dead plane and the
    bathymetry that carries the reference's Caribbean disappears. The fill plate
    is the same mercator matrix, so its pixel for a given world pixel is an exact
    map — no resampling of geometry, only of the source raster.
    """
    import numpy as np
    idx = {p["name"]: p for p in json.loads((OUT / "index.json").read_text())["plates"]}
    src = idx[spec["fill_from"]]
    # index entries still carry the machine path they were baked on; the file
    # next to index.json is the one this checkout can open
    src_file = Path(src["file"])
    if not src_file.is_file():
        src_file = OUT / f"{src['name']}.jpg"
    ref = Image.open(src_file).convert("RGB")
    arr = np.asarray(plate).copy()
    a = np.asarray(ref)
    blank = (np.abs(arr[:, :, 0].astype(int) - 19) < 7) & \
            (np.abs(arr[:, :, 1].astype(int) - 33) < 7) & \
            (np.abs(arr[:, :, 2].astype(int) - 59) < 7)
    if not blank.any():
        return plate
    ys, xs = np.nonzero(blank)
    # world px (at this zoom) -> source plate px
    wx_ = xs + ox
    wy_ = ys + oy
    sx = np.clip((wx_ * (src["wp"] / float(wp)) - src["ox"]).astype(int), 0, a.shape[1] - 1)
    sy = np.clip((wy_ * (src["wp"] / float(wp)) - src["oy"]).astype(int), 0, a.shape[0] - 1)
    arr[ys, xs] = a[sy, sx]
    # the fill source is a coarser zoom, so patched sea shows its tile grid;
    # a soft blur over exactly the patched pixels reads as depth, not as blocks
    soft = np.asarray(Image.fromarray(arr).filter(ImageFilter.GaussianBlur(3.2)))
    m = blank[:, :, None]
    arr = np.where(m, soft, arr)
    print(f"  {spec['name']}: {len(xs)} blank px filled from {src['name']}")
    return Image.fromarray(arr)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    force = "--force" in sys.argv
    index_p = OUT / "index.json"
    doc = json.loads(index_p.read_text()) if index_p.is_file() and not force else {"plates": []}
    have = {p["name"] for p in doc["plates"]} if not force else set()
    for spec in SPECS:
        if args and spec["name"] not in args:
            continue
        if spec["name"] in have:
            print("skip", spec["name"])
            continue
        d = bake(spec)
        doc["plates"] = [p for p in doc["plates"] if p["name"] != d["name"]] + [d]
        index_p.write_text(json.dumps(doc, indent=1))
    print("index", index_p)


if __name__ == "__main__":
    main()
