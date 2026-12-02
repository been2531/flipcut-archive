"""The comparison pair: a small context line under each value and a thin dark backplate.

The reference sets its two big comparison values on the map with a quiet dark card and a small
year beside each figure, so the pair reads as one object instead of two numbers floating on
terrain. Both are styled here from what the narration says (the year of each figure); nothing
is invented for a value whose sentence carries no such word.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import narr_visual as NV  # noqa: E402
import text_styles as TS  # noqa: E402


def _painter():
    return TS.TextStyles.for_episode("modern_geo_route")


def _words(pairs):
    return [{"text": t, "t0": t0, "dur": 0.2} for t, t0 in pairs]


def test_a_year_before_a_figure_is_its_context_label():
    words = _words([("In", 0.0), ("2023,", 0.1), ("a", 0.2), ("record", 0.3),
                    ("26,434", 0.4), ("ships", 0.5), ("made", 0.6), ("that", 0.7),
                    ("crossing.", 0.8)])
    nums = NV.parse_numbers(words)
    assert nums and nums[0].text == "26,434"
    assert nums[0].year == "2023"


def test_the_compare_carries_the_year_of_each_value():
    words = _words([("By", 0.0), ("2024,", 0.1), ("traffic", 0.2), ("collapsed", 0.3),
                    ("by", 0.4), ("half,", 0.5), ("to", 0.6), ("just", 0.7), ("13,213", 0.8)])
    nums = NV.parse_numbers(words)
    prior = {"count": NV.Number(value=26434.0, text="26,434", unit="", kind="count",
                                family="count", t0=0.0, word_index=0, year="2023")}
    cmp_ = NV._find_compare(words, nums, prior)
    assert cmp_
    assert cmp_[0]["new_sub"] == "2024"
    assert cmp_[0]["base_sub"] == "2023"


def test_the_backplate_darkens_the_ground_under_the_value():
    tp = _painter()
    base = Image.new("RGBA", (400, 200), (196, 190, 172, 255))
    plain = base.copy()
    box_plain = tp.draw(plain, (200, 100), "13,213", "count", sub="2024", px=80.0)
    plated = base.copy()
    box = tp.draw(plated, (200, 100), "13,213", "count", sub="2024", px=80.0, plate=True)
    assert box == box_plain
    assert tp.records[-1]["plate"] is True
    # The ring outside the glyphs is the plate's own footprint: it must be darker than the
    # untouched plate, and the glyph block itself must still be there.
    x0, y0, x1, y1 = box
    ring = np.asarray(plated)[max(0, y0 - 10):y1 + 10, max(0, x0 - 10):x1 + 10, :3].mean()
    ref = np.asarray(base)[max(0, y0 - 10):y1 + 10, max(0, x0 - 10):x1 + 10, :3].mean()
    assert ring < ref - 5.0


def test_a_value_with_a_context_line_reserves_the_taller_block():
    tp = _painter()
    bare = tp.ink_size("count", "13,213", None, px=80.0)
    with_sub = tp.ink_size("count", "13,213", "2024", px=80.0)
    assert with_sub[1] > bare[1]
