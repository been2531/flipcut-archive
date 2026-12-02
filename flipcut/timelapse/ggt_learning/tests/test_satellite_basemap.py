"""Satellite basemap: Esri land, calm editorial ocean, one grade at every zoom.

The legacy ``sea_relief_for_zoom`` curve stays (the banding test still owns it). These
tests cover the path the plates actually bake: imagery URL and cache, zero seabed
hillshade, grade bounds, offline fallback, and zoom-to-zoom tone.
"""
from __future__ import annotations

import io
import json
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image
from shapely.geometry import Polygon, box

import ggt_25d as G25
import prep_terrain_borders as P
import region_plates as RP
import text_metrics as TM


ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"


def _hp_std(rgb, sigma=2.0, margin=20) -> float:
    luma = np.asarray(rgb, dtype=np.float32)
    if luma.ndim == 3:
        luma = luma.mean(axis=2)
    low = cv2.GaussianBlur(luma, (0, 0), sigma)
    sl = (luma - low)
    if margin and sl.shape[0] > 2 * margin and sl.shape[1] > 2 * margin:
        sl = sl[margin:-margin, margin:-margin]
    return float(sl.std())


def _seabed(n: int, pixel_res_m: float, wavelength_m: float = 5000.0, amp: float = 700.0) -> np.ndarray:
    """A ridge field whose wavelength is a few kilometres — ETOPO1 texture, not a basin."""
    period = max(2.0, wavelength_m / float(pixel_res_m))
    x = np.arange(n, dtype=np.float32)
    col = (-2200.0 + amp * np.sin(2.0 * np.pi * x / period)).astype(np.float32)
    return np.broadcast_to(col[:, None], (n, n)).copy()


def _sat_hi(rgb_u8: np.ndarray) -> float:
    hsv = cv2.cvtColor(np.asarray(rgb_u8, dtype=np.uint8), cv2.COLOR_RGB2HSV)
    s, v = hsv[:, :, 1], hsv[:, :, 2]
    return float(((s >= 140) & (v >= 100)).mean())


class _Body:
    def __init__(self, data: bytes):
        self._data = data

    def read(self) -> bytes:
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> bool:
        return False


def test_satellite_url_is_esri_world_imagery_zyx():
    assert P.ESRI_WORLD_IMAGERY_URL == ESRI
    assert P.satellite_tile_url(7, 75, 52) == ESRI.format(z=7, y=52, x=75)
    # column and row must not be swapped: Esri's path is {z}/{y}/{x}
    assert "/7/52/75" in P.satellite_tile_url(7, 75, 52)
    assert "/7/75/52" not in P.satellite_tile_url(7, 75, 52)


def test_fetch_caches_tile_and_returns_none_offline(tmp_path, monkeypatch):
    img = Image.new("RGB", (256, 256), (140, 110, 70))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    payload = buf.getvalue()
    calls = {"n": 0}

    def fake_open(req, timeout=20):
        calls["n"] += 1
        assert "World_Imagery" in req.full_url
        assert req.full_url.endswith("/6/25/39")
        return _Body(payload)

    monkeypatch.setattr(urllib.request, "urlopen", fake_open)
    first = P.fetch_satellite_tile(6, 39, 25, tmp_path)
    assert first is not None and first.shape == (256, 256, 3)
    assert calls["n"] == 1
    assert (tmp_path / "esri_wi_6_39_25.jpg").is_file()

    second = P.fetch_satellite_tile(6, 39, 25, tmp_path)
    assert calls["n"] == 1
    assert np.allclose(first, second)

    def offline(req, timeout=20):
        raise OSError("offline")

    monkeypatch.setattr(urllib.request, "urlopen", offline)
    assert P.fetch_satellite_tile(6, 1, 2, tmp_path, tries=2) is None


def test_imagery_holes_fill_instead_of_staying_black():
    rgb = np.full((48, 48, 3), 170, np.uint8)
    valid = np.ones((48, 48), dtype=bool)
    rgb[20:28, 20:28] = 0
    valid[20:28, 20:28] = False
    filled = P.fill_imagery_holes(rgb, valid)
    assert float(filled[24, 24].mean()) > 100


def test_tile_seam_is_a_ramp_not_a_one_pixel_step():
    rgb = np.zeros((64, 512, 3), np.float32)
    rgb[:, :256] = 100.0
    rgb[:, 256:] = 160.0
    valid = np.ones((64, 512), dtype=bool)
    out, _ok = P.feather_rgb_seams(rgb, valid, cols=2, rows=1, feather_px=5)
    # far from the seam the tiles are untouched
    assert np.allclose(out[:, 10], 100.0)
    assert np.allclose(out[:, 500], 160.0)
    seam = out[32, 250:262, 0]
    jumps = np.abs(np.diff(seam))
    assert float(jumps.max()) < 12.0
    assert float(abs(out[32, 256, 0] - out[32, 255, 0])) < float(abs(rgb[32, 256, 0] - rgb[32, 255, 0]))


def test_calm_ocean_has_no_seabed_hillshade():
    fine = _seabed(160, pixel_res_m=600.0)
    coarse = _seabed(160, pixel_res_m=2400.0)
    calm_fine = P.calm_ocean_rgb(fine, "modern_geo", pixel_res_m=600.0)
    calm_coarse = P.calm_ocean_rgb(coarse, "modern_geo", pixel_res_m=2400.0)
    assert _hp_std(calm_fine) < 1.25
    assert _hp_std(calm_coarse) < 1.25
    # the fine plate must not grow ridges the coarse plate hid
    assert _hp_std(calm_fine) < _hp_std(calm_coarse) + 0.75

    hs = P.multi_hillshade(fine, pixel_res_m=600.0, z_exag=2.6)
    legacy = np.asarray(P.render_hypsometric_hillshade(
        fine, hs, "modern_geo", sea_relief=P.sea_relief_for_zoom(8)))
    assert _hp_std(legacy) > _hp_std(calm_fine) * 3.0


def test_flat_ocean_colour_matches_across_zoom_and_palettes():
    elev = np.full((48, 48), -2500.0, np.float32)
    ref = P.calm_ocean_rgb(elev, "modern_geo", pixel_res_m=2400.0)
    for px in (600.0, 1200.0, 20000.0):
        got = P.calm_ocean_rgb(elev, "modern_geo", pixel_res_m=px)
        assert np.max(np.abs(got - ref)) < 0.5
    for z in (3, 6, 7, 8):
        assert P.basemap_sea_relief(z) == 0.0
    # other regions use the same ocean function; only the palette ink changes
    for name in ("historical_war", "biblical"):
        ocean = P.calm_ocean_rgb(elev, name, pixel_res_m=600.0)
        assert ocean.shape == elev.shape + (3,)
        assert _hp_std(ocean) < 0.5


def test_grade_bounds_keep_label_headroom_and_cut_saturation():
    black = P.grade_editorial_rgb(np.zeros((8, 8, 3), np.float32))
    white = P.grade_editorial_rgb(np.full((8, 8, 3), 255.0, np.float32))
    mid = P.grade_editorial_rgb(np.full((8, 8, 3), [120.0, 110.0, 70.0], np.float32))
    assert 8.0 <= float(black.mean()) <= 32.0
    assert 170.0 <= float(white.mean()) <= 210.0
    assert 70.0 <= float(mid.mean()) <= 160.0
    assert float(black.min()) >= 0.0 and float(white.max()) <= 255.0
    # the same RGB grades the same at every zoom: the function has no zoom argument
    assert np.allclose(mid, P.grade_editorial_rgb(np.full((8, 8, 3), [120.0, 110.0, 70.0])))

    vivid = np.full((16, 16, 3), [30, 210, 40], np.uint8)
    graded = P.grade_editorial_rgb(vivid.astype(np.float32)).astype(np.uint8)
    s0 = float(cv2.cvtColor(vivid, cv2.COLOR_RGB2HSV)[:, :, 1].mean())
    s1 = float(cv2.cvtColor(graded, cv2.COLOR_RGB2HSV)[:, :, 1].mean())
    assert s1 < s0 * 0.92

    rng = np.random.default_rng(2)
    tan = np.array([186.0, 158.0, 112.0]) + rng.normal(0.0, 12.0, (100, 100, 3))
    olive = np.array([96.0, 118.0, 64.0]) + rng.normal(0.0, 8.0, (100, 100, 3))
    photo = np.clip(tan, 0, 255)
    photo[:, :30] = np.clip(olive[:, :30], 0, 255)
    graded = P.grade_editorial_rgb(photo)
    locked = P.lock_land_tone(graded, np.ones(photo.shape[:2], np.float32))
    plate = np.clip(graded, 0, 255).astype(np.uint8)
    landed = np.clip(locked, 0, 255).astype(np.uint8)
    assert _sat_hi(plate) < 0.32
    assert _sat_hi(landed) < 0.32
    v_graded = float(np.median(cv2.cvtColor(plate, cv2.COLOR_RGB2HSV)[:, :, 2]))
    v_locked = float(np.median(cv2.cvtColor(landed, cv2.COLOR_RGB2HSV)[:, :, 2]))
    # tone lock pulls a bright desert down, under white/gold label ink and above a crushed black
    assert v_locked < v_graded - 15.0
    assert 70.0 <= v_locked <= 150.0
    assert float(landed.max()) <= 190.0


def test_tone_lock_pulls_zoom_means_together_without_recolouring():
    rng = np.random.default_rng(1)
    tex = rng.normal(0.0, 8.0, (40, 40, 3)).astype(np.float32)
    wide = np.clip(tex + 145.0, 0, 255)
    tight = np.clip(tex + 185.0, 0, 255)
    mask = np.ones((40, 40), np.float32)
    a = P.lock_land_tone(wide, mask)
    b = P.lock_land_tone(tight, mask)
    gap0 = abs(float(wide.mean()) - float(tight.mean()))
    gap1 = abs(float(a.mean()) - float(b.mean()))
    assert gap0 > 30.0
    assert gap1 < gap0 * 0.65

    green = np.full((24, 24, 3), [40.0, 150.0, 55.0], np.float32)
    locked = P.lock_land_tone(green, np.ones((24, 24), np.float32))
    assert float(locked[..., 1].mean()) > float(locked[..., 0].mean()) + 25.0


def test_composite_masks_land_and_keeps_ocean_calm():
    n = 120
    elev = _seabed(n, pixel_res_m=600.0)
    elev[:, :50] = 420.0
    sat = np.zeros((n, n, 3), np.float32)
    sat[:, :50] = (168.0, 122.0, 78.0)
    sat[:, 50:] = (30.0, 90.0, 140.0)  # photographic water the mask must replace
    valid = np.ones((n, n), dtype=bool)
    out, stats = P.composite_satellite_basemap(
        elev, sat, valid, "modern_geo", pixel_res_m=600.0)
    assert stats["basemap_mode"] == "satellite"
    assert stats["ocean_mode"] == "calm_editorial"
    assert stats["sea_relief"] == 0.0
    assert stats["sat_coverage"] == 1.0
    land = out[40:80, 15:35]
    sea = out[40:80, 80:110]
    assert float(land[:, :, 0].mean()) > float(land[:, :, 2].mean())
    assert float(sea[:, :, 2].mean()) > float(sea[:, :, 0].mean()) + 25.0
    assert _hp_std(sea, margin=4) < 1.25
    # OpenCV ocean detector used by the side-by-side QC (hue 82-118, S>=45)
    hsv = cv2.cvtColor(out, cv2.COLOR_RGB2HSV)
    sea_m = hsv[:, 80:, :]
    detected = ((sea_m[:, :, 0] >= 82) & (sea_m[:, :, 0] <= 118)
                & (sea_m[:, :, 1] >= 45) & (sea_m[:, :, 2] >= 20))
    assert float(detected.mean()) > 0.9
    assert _sat_hi(out) < 0.32


def test_polygon_closes_an_inland_dem_hole():
    elev = np.full((80, 80), -80.0, np.float32)
    poly = np.zeros((80, 80), np.float32)
    poly[12:48, 12:48] = 1.0
    sat = np.full((80, 80, 3), [160.0, 110.0, 70.0], np.float32)
    valid = np.ones((80, 80), dtype=bool)
    out, stats = P.composite_satellite_basemap(
        elev, sat, valid, "modern_geo", pixel_res_m=800.0, poly_mask=poly)
    assert stats["basemap_mode"] == "satellite"
    inside = out[28, 28].astype(int)
    outside = out[70, 70].astype(int)
    assert int(inside[0]) > int(inside[2])
    assert int(outside[2]) > int(outside[0]) + 25

    geom = box(10, 10, 40, 40)
    hole = Polygon([(18, 18), (30, 18), (30, 30), (18, 30)])
    ring = Polygon(geom.exterior.coords, [list(hole.exterior.coords)])
    mask = P.rasterize_land_polygons([("land", ring)], 64, 64)
    assert mask[14, 14] == pytest.approx(1.0)
    assert mask[24, 24] == pytest.approx(0.0)
    assert mask[5, 5] == pytest.approx(0.0)


def test_low_coverage_and_missing_imagery_fall_back_without_seabed_noise():
    elev = _seabed(96, pixel_res_m=600.0)
    elev[:, :30] = 300.0
    sat = np.full(elev.shape + (3,), [180.0, 40.0, 40.0], np.float32)
    valid = np.zeros(elev.shape, dtype=bool)
    valid[:8, :8] = True
    out, stats = P.composite_satellite_basemap(
        elev, sat, valid, "modern_geo", pixel_res_m=600.0)
    assert stats["basemap_mode"] == "dem_fallback"
    assert stats["ocean_mode"] == "calm_editorial"
    assert stats["sea_relief"] == 0.0
    assert stats["sat_coverage"] < P.SAT_COVERAGE_MIN
    assert _hp_std(out[:, 50:], margin=8) < 1.5

    bare, bare_stats = P.composite_satellite_basemap(
        elev, None, None, "modern_geo", pixel_res_m=600.0)
    assert bare_stats["basemap_mode"] == "dem_fallback"
    assert bare_stats["sea_relief"] == 0.0
    assert _hp_std(bare[:, 50:], margin=8) < 1.5
    # fallback land is the muted hypsometric ink, not the failed red imagery
    assert float(bare[20, 10, 0]) < 160.0


def test_plate_names_and_metadata_reject_stale_dem_plates(tmp_path, monkeypatch):
    region = {"name": "red_sea", "bbox": [32.0, 12.0, 50.0, 31.0]}
    plans = RP.plan_ladder(region)
    zooms = {p["z"] for p in plans}
    assert {6, 7, 8} <= zooms
    for p in plans:
        assert p["name"].endswith("_" + RP.plate_cache_id("plate", p["z"], p["bbox"]))
        assert "red_sea" in p["name"]
    world = RP.plate_cache_id("world", 3, [-180.0, -82.0, 180.0, 82.0])
    assert world != RP.plate_cache_id("plate", 3, [-180.0, -82.0, 180.0, 82.0])

    bbox = [32.0, 12.0, 50.0, 31.0]
    current = RP.plate_cache_id("plate", 8, bbox)
    monkeypatch.setattr(P, "BASEMAP_VERSION", "sat-editorial-v9")
    assert RP.plate_cache_id("plate", 8, bbox) != current

    jpg = tmp_path / "plate.jpg"
    Image.new("RGB", (128, 128), (20, 60, 80)).save(jpg, quality=90)
    meta = tmp_path / "plate.json"

    def write(doc):
        doc = dict(doc, file=str(jpg))
        meta.write_text(json.dumps(doc), encoding="utf-8")

    write({"basemap_mode": "dem", "ocean_mode": "bathymetry_relief", "basemap_version": "old"})
    assert RP.plate_meta_current(meta) is False
    write({"basemap_version": "sat-editorial-v1", "ocean_mode": "calm_editorial",
           "basemap_mode": "dem_fallback"})
    assert RP.plate_meta_current(meta) is False
    write({"basemap_version": "sat-editorial-v1", "ocean_mode": "calm_editorial",
           "basemap_mode": "satellite"})
    # version was monkeypatched above, so the previous baked version must not hit
    assert RP.plate_meta_current(meta) is False
    write({"basemap_version": "sat-editorial-v9", "ocean_mode": "calm_editorial",
           "basemap_mode": "satellite"})
    assert RP.plate_meta_current(meta) is True
    assert jpg.stat().st_size > 500


def test_graded_land_keeps_white_labels_above_the_contrast_gate():
    """A country fill over the graded land must leave white ink at WCAG >= 3.

    The render blends ``#E2762C`` at alpha 0.86 over the plate (episode_render solid_fill).
    On the first satellite render that fill measured 2.82 for EGYPT and the $4B/$10B chips.
    """
    rng = np.random.default_rng(4)
    desert = np.clip(np.array([210.0, 180.0, 130.0]) + rng.normal(0.0, 10.0, (48, 48, 3)), 0, 255)
    graded = P.lock_land_tone(P.grade_editorial_rgb(desert), np.ones((48, 48), np.float32))
    med = np.median(graded.reshape(-1, 3), axis=0)
    orange = np.array([226.0, 118.0, 44.0], np.float32)
    gap = 0.86 * orange + 0.14 * med
    bg = float(TM._lum(gap.reshape(1, 1, 3))[0, 0])
    ink = float(TM._lum(np.array([[[255, 255, 255]]], np.float32))[0, 0])
    assert TM.wcag(ink, bg) >= 3.15
    # a mild 2.5D lift (the satellite scale) must not push crests into caption-glyph white
    assert float(np.percentile(graded, 98)) * (1.0 + 0.85 * 1.4 * G25.SATELLITE_RELIEF_SCALE) < 198.0


def test_satellite_plate_keeps_a_calm_relief():
    full = G25.terrain_relief_for_plate({"basemap_mode": "dem"}, 1.0, 1.0)
    calm = G25.terrain_relief_for_plate({"basemap_mode": "satellite"}, 1.0, 1.0)
    untouched = G25.terrain_relief_for_plate({}, 0.5, 0.8)
    assert full == (1.0, 1.0)
    assert untouched == (0.5, 0.8)
    assert calm[0] == pytest.approx(G25.SATELLITE_RELIEF_SCALE)
    assert calm[1] == pytest.approx(G25.SATELLITE_SHADOW_SCALE)
    assert calm[0] < 0.35


def test_satellite_source_is_not_episode_specific():
    src = Path(P.__file__).read_text(encoding="utf-8")
    body = src.split("def composite_satellite_basemap", 1)[1].split("\ndef render_hypsometric", 1)[0]
    assert "if ep ==" not in src
    for name in ("red_sea", "hormuz_strait", "panama_canal"):
        assert name not in body
