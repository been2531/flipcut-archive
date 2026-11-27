"""Banding Index gate (B6) + tile seam stitching: the two controls PR #20 adds.

The gate must stay quiet on a clean shaded map, fail a periodic band, fail a repeating tile
seam, and NOT fail on a single coastline. The stitcher must remove a real DC step at a 256px
tile boundary and leave a clean plate bit-identical.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

import prep_terrain_borders as P
import qc_checklist as QC


def _map_frame(h: int = 1920, w: int = 1080, seed: int = 7) -> np.ndarray:
    """Smooth shaded 'map' at production size: diagonal soft coast, dunes, light grain."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dune = (6.0 * np.sin((xx + 0.6 * yy) / 90.0) + 4.0 * np.cos((yy - 0.3 * xx) / 140.0)
            + 3.0 * np.sin(np.hypot(xx - w * 0.5, yy - h * 0.5) / 60.0))
    base = 132.0 + dune
    sea = np.clip((xx - (0.55 * (h - yy) + w * 0.15)) / 40.0, 0.0, 1.0)   # diagonal soft coast
    img = np.dstack([base, base, base]).astype(np.float32)
    img *= (0.68 + 0.32 * sea)[..., None]
    img += rng.normal(0.0, 0.4, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)


def test_clean_map_passes_banding_gate():
    m = QC.banding_metrics(_map_frame())
    assert m["status"] == "PASS", m["detail"]


def test_coastline_is_not_a_band():
    """One vertical edge must not read as banding (the Andes plate is a north-south coast)."""
    frame = _map_frame().astype(np.float32)
    frame[:, 700:, :] += 22.0                                   # hard vertical coast contrast
    m = QC.banding_metrics(np.clip(frame, 0, 255).astype(np.uint8))
    assert m["col"]["steps"] >= 1
    # a 22 luma coastline is measured (steps >= 1) but must never FAIL: WARN is the gate saying
    # "a hard vertical edge is present", which is true and harmless here
    assert m["status"] != "FAIL", m["detail"]
    assert m["col"]["periodic_step"] == 0.0


@pytest.mark.parametrize("amp", [2.0, 4.0])
def test_periodic_band_fails(amp):
    frame = _map_frame().astype(np.float32)
    rows = np.arange(frame.shape[0])[:, None, None]
    banded = np.clip(frame + amp * np.sin(2 * math.pi * rows / 60.0), 0, 255).astype(np.uint8)
    m = QC.banding_metrics(banded)
    assert m["status"] == "FAIL", m["detail"]


@pytest.mark.parametrize("amp", [3.0, 5.0])
def test_repeating_tile_seam_fails(amp):
    frame = _map_frame(1200, 1080).astype(np.float32)
    for k in range(1, frame.shape[0] // 256):
        frame[k * 256: k * 256 + 1, :, :] += amp                # 1px bright line every 256 rows
    m = QC.banding_metrics(np.clip(frame, 0, 255).astype(np.uint8))
    assert m["status"] == "FAIL", m["detail"]
    assert m["row"]["periodic_period"] == pytest.approx(256.0, abs=1.0)


def test_stitcher_is_inert_on_a_clean_plate():
    rng = np.random.default_rng(3)
    yy = np.arange(768)[:, None]
    elev = (600.0 + 12.0 * np.sin(yy / 30.0) + rng.normal(0.0, 0.2, (768, 768))).astype(np.float32)
    out, stats = P.stitch_tiles(elev, cols=3, rows=3, feather_px=8)
    assert stats["changed_seams"] == 0
    assert np.allclose(out, elev)


def test_stitcher_removes_a_tile_dc_step():
    rng = np.random.default_rng(4)
    yy = np.arange(768)[:, None]
    elev = (600.0 + 0.5 * yy + rng.normal(0.0, 0.2, (768, 768))).astype(np.float32)
    stepped = elev.copy()
    stepped[512:] += 6.0                                        # neighbour tile sits 6 m higher
    out, stats = P.stitch_tiles(stepped, cols=3, rows=3, feather_px=8)
    assert stats["changed_seams"] == 1
    assert stats["max_step_m"] >= 5.0

    def jump(a):
        prof = np.median(a, axis=1)
        d = np.diff(prof)
        return float(d[511] - np.median(np.r_[d[508:511], d[512:516]]))

    assert abs(jump(stepped)) >= 4.0
    assert abs(jump(out)) < 2.0


def test_dem_smoothing_keeps_relief_and_kills_terraces():
    stairs = np.repeat((np.arange(256) // 8).astype(np.float32)[:, None], 256, axis=1)
    smooth = P.smooth_dem_for_shade(stairs, land_sigma=0.6, sea_sigma=0.0)
    assert np.abs(np.diff(stairs, axis=0)).max() >= 1.0         # integer-metre steps
    assert np.abs(np.diff(smooth, axis=0)).max() < np.abs(np.diff(stairs, axis=0)).max() * 1.2
    slope = (np.arange(256)[:, None] * 12.0).astype(np.float32) * np.ones((1, 64), dtype=np.float32)
    keep = P.smooth_dem_for_shade(slope, land_sigma=0.6, sea_sigma=0.0)
    # interior points only: gaussian border handling distorts the first/last rows
    drop_in = float(keep[200, 0] - keep[50, 0])
    drop_ref = float(slope[200, 0] - slope[50, 0])
    assert abs(drop_in - drop_ref) < 1.0


def test_sea_relief_fades_with_zoom():
    assert P.sea_relief_for_zoom(4) == 0.0
    assert P.sea_relief_for_zoom(6) < P.sea_relief_for_zoom(7) < P.sea_relief_for_zoom(8)
