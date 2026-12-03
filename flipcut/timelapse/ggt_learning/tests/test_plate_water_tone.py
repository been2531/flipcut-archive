"""Plate water: the sea reads as the reference's water tone at every exposure (G-ASSET-PLATE).

The gate samples the plate under a hull and asks it to be water (`b >= r-8` and `b > 62`); the
learned reference ocean is `#2B5261` (`map_color.ocean_hex[0]`, HSV 0.55 / 0.38). These tests
hold the three plate steps that put our water there - the tone lock, the night sea and the
canal paint - plus the reason they exist: the OLD grade left deep water at `rgb(13,45,60)`
(water, 1 unit under the gate's floor) and the old night plate at `rgb(11,14,19)` (not water at
all). No gate threshold is touched here.
"""
from __future__ import annotations

import numpy as np
import pytest

import ggt_level as GL
import reference_extras as RE

W, H = GL.W, GL.H
OCEAN = (43, 82, 97)          # #2B5261, the measured reference ocean
GATE_B = 62


def _plate(land_rgb=(150, 140, 110), sea_rgb=(13, 45, 60), sea_frac=0.4, h=240, w=320):
    frame = np.zeros((h, w, 3), np.uint8)
    frame[:, :] = np.array(land_rgb[::-1], np.uint8)                 # BGR
    cut = int(w * sea_frac)
    frame[:, :cut] = np.array(sea_rgb[::-1], np.uint8)
    return frame


def _sea_median(frame_bgr):
    f = frame_bgr.astype(np.float32)
    m = (f[..., 0] - f[..., 2]) > 8                                   # B-R, BGR
    assert m.sum() > 100
    b, g, r = (float(v) for v in np.median(f[m], axis=0))
    return r, g, b


def test_water_mask_reads_blue_dominant_water_and_ignores_land():
    frame = _plate()
    m = GL.water_mask(frame)
    assert m[:160, :120].mean() > 0.9                                # sea: blue dominant
    assert m[:160, -90:].mean() < 0.05                               # desert: red dominant


def test_the_old_grade_water_fails_the_plate_gate_and_the_lock_lifts_it():
    old = _plate()                                                    # what satellite_look left
    r0, _g0, b0 = _sea_median(old)
    assert b0 < GATE_B and b0 >= r0 - 8                              # water, but 1-2 units short
    locked = GL.ocean_tone_lock(old, 0.55, 0.38)
    r1, g1, b1 = _sea_median(locked)
    assert b1 > GATE_B + 10                                          # water with margin
    assert b1 >= r1 - 8
    assert abs(r1 - OCEAN[0]) < 12 and abs(b1 - OCEAN[2]) < 12       # lands on the reference tone
    # land is not touched: the mask is the water's own blue excess
    assert np.allclose(locked[-20:, -20:], old[-20:, -20:], atol=1)


def test_the_lock_keeps_the_depth_gradient_inside_the_water():
    frame = np.zeros((40, 300, 3), np.uint8)
    frame[:, :150] = np.array((60, 40, 13), np.uint8)                # deep: BGR of (13,40,60)
    frame[:, 150:] = np.array((85, 60, 26), np.uint8)                # shelf: BGR of (26,60,85)
    out = GL.ocean_tone_lock(frame, 0.55, 0.38)
    deep = out[:, :120].reshape(-1, 3).astype(float)
    shelf = out[:, 180:].reshape(-1, 3).astype(float)
    assert shelf.mean() > deep.mean()                                # still a gradient, not a flat fill


def test_canal_water_paint_is_blue_dominant_so_the_lock_and_gate_read_it_as_water():
    ex = RE.ReferenceExtras()
    land = np.full((H, W, 3), 90, np.uint8)
    land[...] = np.array((90, 130, 140), np.uint8)                   # olive land, BGR

    class Grid:                                                       # every cell is a waterway
        ny = nx = 64
        wcls = np.ones((64, 64), np.uint8)
        land = np.zeros((64, 64), bool)

        @staticmethod
        def _xy(lon_g, lat_g):
            return np.full(lon_g.shape, 32.0), np.full(lat_g.shape, 32.0)

    out = ex.canal_water(land, Grid(), 43.4, 12.6, 4.0,
                         color_hex=str(ex.t["map_color"].get("canal_water_hex") or "#4E7A86"))
    px = out[H // 2, W // 2].astype(np.int32)
    assert int(px[0]) - int(px[2]) > 8                               # B-R: water, not land


def test_night_sea_is_a_deeper_member_of_the_same_water_family():
    day = _plate(sea_rgb=OCEAN, sea_frac=0.5)
    night_sea = tuple(int(round(c * 0.86)) for c in OCEAN)
    night = GL.night_frame(day, sea=night_sea)
    r, _g, b = _sea_median(night)
    assert b > GATE_B                                                # a hull at night sits on water
    assert b >= r - 8
    assert b < OCEAN[2]                                              # ... and it is darker than day
    # land ink still reads as land (warm, red dominant), so the night plate keeps its two tones
    land = night[day.shape[0] // 2, day.shape[1] - 20].astype(int)
    assert land[2] - land[0] > 8                                     # BGR: R - B, warm land
