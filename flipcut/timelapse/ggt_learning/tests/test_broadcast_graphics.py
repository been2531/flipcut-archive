"""Broadcast-grade map marks: smooth water routes, name-safe captions, editorial pins.

These are the shared drawing rules. No episode id is branched on.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))

import episode_kit as K  # noqa: E402
import ggt_env as GE  # noqa: E402
import vessel_water as VW  # noqa: E402


def _turn_deg(pts) -> list[float]:
    out = []
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        v1 = (b[0] - a[0], b[1] - a[1])
        v2 = (c[0] - b[0], c[1] - b[1])
        n1, n2 = math.hypot(*v1), math.hypot(*v2)
        if n1 < 1e-9 or n2 < 1e-9:
            continue
        dot = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
        out.append(math.degrees(math.acos(dot)))
    return out


def test_open_water_staircase_becomes_a_curve():
    stair = []
    for i in range(24):
        stair.append((float(i) * 0.05, 0.0 if i % 2 == 0 else 0.05))
    raw = max(_turn_deg(stair))
    smooth = VW.smooth_route_geometry(
        stair, lambda lon, lat: True, lambda lon, lat: 80.0, steps=4, max_pts=800)
    assert smooth[0] == pytest.approx(stair[0])
    assert smooth[-1] == pytest.approx(stair[-1])
    assert max(_turn_deg(smooth)) < raw * 0.45
    assert len(smooth) > len(stair)


def test_a_strait_corner_is_not_cut_across_land():
    # The diagonal of this corner is land. The two bend vertices are a narrow channel.
    poly = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (2.0, 1.0)]

    def allowed(lon, lat):
        # Water is a band around the polyline, not the shortcut across the corner.
        on_first = abs(lat) < 0.08 and 0.0 <= lon <= 1.05
        on_second = abs(lon - 1.0) < 0.08 and 0.0 <= lat <= 1.05
        on_third = abs(lat - 1.0) < 0.08 and 1.0 <= lon <= 2.0
        return on_first or on_second or on_third

    def dist(lon, lat):
        return 2.0 if allowed(lon, lat) else 40.0

    smooth = VW.smooth_route_geometry(poly, allowed, dist, steps=3, max_pts=400)
    assert smooth[0] == pytest.approx(poly[0])
    assert smooth[-1] == pytest.approx(poly[-1])
    for lon, lat in smooth:
        assert allowed(lon, lat), (lon, lat)
    # The shortcut across the dry corner would pass near (1.4, 0.4). It must not.
    assert all(not (p[0] > 1.15 and p[1] < 0.7) for p in smooth)


def test_bab_el_mandeb_stays_on_one_caption_line():
    font = GE.load_font("inter", 64, 700)
    words = [
        {"text": t, "t0": i * 0.3, "dur": 0.25}
        for i, t in enumerate(
            "At its narrowest Bab el-Mandeb is only about 30 kilometers wide".split())
    ]
    chunks = K.caption_chunks(words, font, 848.0, max_words=4)
    texts = [" ".join(w["text"] for w in ch) for ch in chunks]
    assert any("Bab el-Mandeb" in line for line in texts)
    assert all("el-Mandeb" not in line or "Bab el-Mandeb" in line for line in texts)
    # The four-word greedy split used to open the next line on the particle.
    assert texts[1].startswith("Bab el-Mandeb")


def test_other_geographic_names_are_atoms():
    words = [{"text": t} for t in
             "through the Suez Canal and the Red Sea then the Strait of Hormuz and the Panama Canal".split()]
    atoms = [" ".join(w["text"] for w in a) for a in K.caption_atoms(words)]
    assert "Suez Canal" in atoms
    assert "Red Sea" in atoms
    assert "Strait of Hormuz" in atoms
    assert "Panama Canal" in atoms


def test_a_long_name_still_obeys_the_width_budget():
    font = GE.load_font("inter", 64, 700)
    # Four title-case words that together exceed a tiny width must split rather
    # than paint an illegal line. The rule yields to the measured width gate.
    words = [{"text": t, "t0": 0.0, "dur": 0.2} for t in ["Cape", "of", "Good", "Hope"]]
    chunks = K.caption_chunks(words, font, max_w=40.0, max_words=4)
    assert len(chunks) > 1
    assert all(sum(1 for _ in ch) >= 1 for ch in chunks)


def test_map_target_is_a_ring_with_a_centre_not_a_teardrop():
    ov = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
    K.draw_map_target(ov, 120, 120, t=0.4, radius=22.0, alpha=1.0)
    a = np.asarray(ov)[:, :, 3]
    assert a.max() > 180
    ys, xs = np.where(a > 20)
    h, w = ys.max() - ys.min(), xs.max() - xs.min()
    assert 0.75 <= w / max(1, h) <= 1.35          # round, not a tall teardrop
    assert a[120, 120] > 180                       # centre dot
    assert a[120, 128] < 90                        # open interior, not a filled disc


def test_route_stroke_is_antialiased_and_has_a_halo():
    ov = Image.new("RGBA", (400, 200), (0, 0, 0, 0))
    pts = [(20, 100), (80, 40), (160, 150), (300, 60), (380, 120)]
    K.paint_aa_route(ov, pts, core=(255, 196, 64, 240), halo=(8, 10, 14, 210),
                     core_w=6, halo_w=11, arrow=True, arrow_size=14)
    rgb = np.asarray(ov)
    assert rgb[:, :, 3].max() > 150
    # A hard 1-bit polyline has no partial alpha. The halo and the AA edge do.
    partial = ((rgb[:, :, 3] > 8) & (rgb[:, :, 3] < 230)).sum()
    assert partial > 40
    # Dark halo pixels sit beside the gold core.
    gold = (rgb[:, :, 0] > 180) & (rgb[:, :, 1] > 120) & (rgb[:, :, 3] > 100)
    dark = (rgb[:, :, 0] < 40) & (rgb[:, :, 3] > 40)
    assert gold.any() and dark.any()


def test_vector_arrow_and_reticle_are_not_solid_blobs():
    ov = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    K.draw_vector_arrow(ov, (40, 240), (40, 60), fill=(228, 68, 52, 235), width=5, head=16)
    K.draw_reticle(ov, 200, 150, 36, fill=(255, 214, 96, 235), width=3, ticks=True)
    a = np.asarray(ov)[:, :, 3]
    assert a.max() > 150
    assert ((a > 8) & (a < 230)).sum() > 30
    # The reticle's interior, inside the ring, is clear.
    assert a[150, 200] < 40


def test_soft_wake_trails_the_stern_and_stays_translucent():
    ov = Image.new("RGBA", (400, 200), (0, 0, 0, 0))
    ship = Image.new("RGBA", (80, 24), (180, 186, 190, 255))
    K.paste_ship_with_wake(ov, 220, 100, 0.0, 90.0, ship, None, with_wake=False,
                           inst_speed_px_s=80.0)
    a = np.asarray(ov)[:, :, 3]
    # Bow points +x. The trail is astern, to the left of the hull, and not opaque.
    stern_side = a[90:110, 40:170]
    assert stern_side.max() > 20
    assert stern_side.max() < 200
    assert a[100, 220] > 200                              # the hull itself is solid
