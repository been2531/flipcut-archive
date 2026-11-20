"""Unit tests for `cutout_straighten` — the device, and the episode glue.

    cd ggt_template/v2core && python3 -m unittest discover -s tests -v

No episode is rendered here: the geometry, the pull, the scale and the board
spec are checked as math and as pixels, which is what the QC gates then re-check
on the delivered frames.
"""
from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # v2core/
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))

import numpy as np                                      # noqa: E402
from PIL import Image                                   # noqa: E402

import cutout_straighten as cs                          # noqa: E402
import gv2                                              # noqa: E402


def _wave(n=40, amp=30.0, length=600.0):
    return [(length * i / (n - 1), amp * math.sin(i / 3.0)) for i in range(n)]


class Geometry(unittest.TestCase):
    def test_resample_keeps_ends_and_count(self):
        pts = _wave()
        out = cs.resample(pts, 17)
        self.assertEqual(len(out), 17)
        self.assertAlmostEqual(out[0][0], pts[0][0], places=6)
        self.assertAlmostEqual(out[-1][0], pts[-1][0], places=6)
        # re-spacing a curve cuts its corners: the length may shorten a little,
        # it may never grow
        self.assertLessEqual(cs.arc_len(out)[-1], cs.arc_len(pts)[-1] + 1e-9)
        self.assertGreater(cs.arc_len(out)[-1], 0.97 * cs.arc_len(pts)[-1])

    def test_canonical_puts_the_chord_on_x(self):
        pts = _wave()
        canon, arc, ang = cs.canonical(pts)
        self.assertAlmostEqual(canon[0][0], 0.0, places=9)
        self.assertAlmostEqual(canon[0][1], 0.0, places=9)
        self.assertAlmostEqual(canon[-1][1], 0.0, places=6)
        self.assertGreater(canon[-1][0], 0.0)
        self.assertAlmostEqual(arc, cs.arc_len(pts)[-1], delta=1e-9)
        self.assertAlmostEqual(ang, 0.0, delta=0.7)      # a shallow wave

    def test_pull_lands_every_vertex_on_the_row(self):
        canon, _arc, _a = cs.canonical(_wave())
        out = cs.pull(canon, 1.0, (100.0, 500.0), 900.0)
        self.assertTrue(all(abs(p[1] - 500.0) < 1e-6 for p in out))
        self.assertAlmostEqual(out[0][0], 100.0, places=6)
        self.assertAlmostEqual(out[-1][0], 1000.0, places=6)

    def test_pull_keeps_the_tail_shape_before_it_moves(self):
        canon, _arc, _a = cs.canonical(_wave())
        out = cs.pull(canon, 0.0, (0.0, 0.0), 600.0)
        # nothing on the row yet: the first vertex is at the origin, the rest is
        # rigidly carried (the same relative shape, same y excursions)
        self.assertAlmostEqual(out[0][0], 0.0, places=6)
        self.assertAlmostEqual(out[0][1], 0.0, places=6)
        self.assertGreater(max(abs(p[1]) for p in out), 5.0)

    def test_pull_is_monotone_in_length(self):
        canon, _arc, _a = cs.canonical(_wave())
        lens = []
        for f in (0.0, 0.25, 0.5, 0.75, 1.0):
            out = cs.pull(canon, f, (0.0, 0.0), 800.0)
            lens.append(out[-1][0])
        self.assertEqual(lens, sorted(lens))


class RibbonAndBoard(unittest.TestCase):
    def setUp(self):
        self.cam = gv2.Cam(-52.7, 3.3, 14.5)
        self.pts = [(-51.6, 4.5), (-52.2, 3.9), (-53.0, 3.2), (-54.0, 2.5)]
        self.r = cs.Ribbon(self.pts, 730, "BRAZIL", self.cam, row=0.5,
                           t_fly=(0.0, 0.5), t_pull=(0.5, 1.2), lift=(0.0, 0.0))

    def test_end_length_is_km_times_scale(self):
        pts, alpha, _s = self.r.state(1.3, 100.0, 1.08)
        L = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        self.assertAlmostEqual(L, 730 * 1.08, delta=1.0)
        self.assertAlmostEqual(alpha, 1.0)
        self.assertAlmostEqual(pts[0][0], 100.0, delta=0.01)
        self.assertAlmostEqual(pts[0][1], 0.5 * 1920, delta=0.01)

    def test_scale_is_the_only_thing_km_changes(self):
        two = cs.Ribbon(self.pts, 365, "HALF", self.cam, row=0.5,
                        t_fly=(0.0, 0.5), t_pull=(0.5, 1.2), lift=(0.0, 0.0))
        a, _al, _s = self.r.state(1.3, 0.0, 1.0)
        b, _bl, _s = two.state(1.3, 0.0, 1.0)
        la = sum(math.dist(a[i], a[i + 1]) for i in range(len(a) - 1))
        lb = sum(math.dist(b[i], b[i + 1]) for i in range(len(b) - 1))
        self.assertAlmostEqual(la / lb, 2.0, delta=0.01)

    def test_board_from_story_uses_the_story_measure(self):
        ep = ROOT.parent / "episodes" / "v2" / "france_brazil_border"
        story = json.loads((ep / "story_v2.json").read_text())
        beat = {
            "id": "test_board",
            "cutout": {
                "x0": 0.135, "px_per_km": 1.0, "diff": ["SPAIN", "BRAZIL"],
                "gap_label": "107 km",
                "ribbons": [
                    {"measure": ["b08_730", "730 km"], "km": 730, "name": "BRAZIL",
                     "row": 0.5, "cam": [-52.7, 3.3, 14.5],
                     "fly": [0.0, 0.4], "pull": [0.4, 1.0], "label_t": 1.0},
                    {"measure": ["b02_spain", "623 km"], "km": 623, "name": "SPAIN",
                     "row": 0.33, "cam": [0.3, 43.3, 15.0], "from_map": False,
                     "fly": [1.0, 1.2], "pull": [1.2, 1.8], "label_t": 1.6},
                ],
            },
        }
        board = cs.board_for_beat(story, beat, cam_factory=gv2.Cam)
        self.assertEqual([r.name for r in board.ribbons], ["BRAZIL", "SPAIN"])
        self.assertEqual([r.km for r in board.ribbons], [730, 623])
        # the polyline is the story's own 380-point border, not a redrawn one
        self.assertGreater(len(board.ribbons[0].pts_map), 100)
        t_end = 2.0
        for r in board.ribbons:
            pts, _a, _s = r.state(t_end, board.x0, board.ppk)
            L = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
            self.assertAlmostEqual(L, r.km * board.ppk, delta=2.0)
            self.assertAlmostEqual(pts[0][0], board.x0, delta=0.01)
        # 2 names + 2 numbers once both labels are up, + the gap once it grows
        self.assertEqual(len(board.boxes(t_end)), 4)
        self.assertEqual(len(board.boxes(2.6)), 5)
        self.assertEqual(len(board.boxes(0.0)), 0)

    def test_draw_needs_rgba_and_paints_the_ink(self):
        board = cs.CutoutStraighten(
            [cs.Ribbon(self.pts, 300, "A", self.cam, row=0.5, t_fly=(0, 0.3),
                       t_pull=(0.3, 0.8), lift=(0, 0)),
             cs.Ribbon(self.pts, 420, "B", self.cam, row=0.35, t_fly=(0, 0.3),
                       t_pull=(0.3, 0.8), lift=(0, 0), label_t=0.9)],
            x0=0.1, px_per_km=1.0, diff=("A", "B"), gap_label="120 km")
        with self.assertRaises(ValueError):
            board.draw(Image.new("RGB", (cs.W, cs.H)), 1.0)
        fr = Image.new("RGBA", (cs.W, cs.H), (10, 20, 30, 255))
        board.draw(fr, 2.0)
        a = np.asarray(fr.convert("RGB"))
        cream = (a[:, :, 0] > 240) & (a[:, :, 1] > 235) & (a[:, :, 2] > 200)
        self.assertGreater(int(cream.sum()), 2000)            # two ribbons are drawn
        gold = (np.abs(a[:, :, 0].astype(int) - 231) < 12) & \
               (np.abs(a[:, :, 1].astype(int) - 189) < 14) & \
               (np.abs(a[:, :, 2].astype(int) - 120) < 20)
        self.assertGreater(int(gold.sum()), 300)              # the difference tail
        xs = np.where(gold.any(axis=0))[0]
        self.assertAlmostEqual(float(xs.max() - xs.min() + 1), 120 + 11, delta=6)

    def test_boxes_are_inside_the_frame(self):
        board = cs.CutoutStraighten(
            [cs.Ribbon(self.pts, 730, "BRAZIL", self.cam, row=0.5, t_fly=(0, 0.3),
                       t_pull=(0.3, 0.8), lift=(0, 0), label_t=0.8),
             cs.Ribbon(self.pts, 623, "SPAIN", self.cam, row=0.33, t_fly=(0, 0.3),
                       t_pull=(0.3, 0.8), lift=(0, 0), label_t=0.8)],
            x0=0.135, px_per_km=1.08, diff=("SPAIN", "BRAZIL"), gap_label="107 km")
        for _nm, bx in board.boxes(2.0):
            self.assertGreaterEqual(bx[0], -1)
            self.assertLessEqual(bx[2], cs.W + 1)
            self.assertGreaterEqual(bx[1], -1)
            self.assertLessEqual(bx[3], cs.H + 1)


if __name__ == "__main__":
    unittest.main()
