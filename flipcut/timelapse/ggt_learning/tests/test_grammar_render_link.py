"""Linkage regression: change a learned value -> the rendered frame changes.

The owner's rule: a learned table that only QC reads is a table the renderer does not use,
and that is the mistake this repository keeps paying for. So these tests do not check that a
key exists; they draw through the renderer's own functions and compare pixels.

What is exercised
  * ``episode_render.op_dot``          the accent ink of a drawn dot (visual grammar)
  * ``text_styles.TextStyles.draw``    the label layer that paints every place/water/number
                                       label (learned_text_styles + typography grammar)
  * ``episode_render._narr_ramp``      the fade a narration graphic enters with (motion grammar)

Each test writes a modified copy of the learned JSON into a temporary root, loads it through the
same ``style_system`` / ``text_styles`` entry the renderer uses, and asserts the pixel result moved.
"""
from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

import episode_render as ER
import style_system as SS
import text_styles as TS

HERE = Path(__file__).resolve().parents[1]


def _grammar_root(tmp_path: Path, mutate) -> Path:
    """A temp root whose learned_grammar.json is the committed one with ``mutate`` applied."""
    doc = json.loads((HERE / "learned_grammar.json").read_text())
    mutate(doc)
    (tmp_path / "learned_grammar.json").write_text(json.dumps(doc, ensure_ascii=False))
    shutil.copy(HERE / "learned_text_styles.json", tmp_path / "learned_text_styles.json")
    return tmp_path


def _ink_stats(img: Image.Image) -> dict:
    a = np.asarray(img.convert("RGBA"))
    alpha = a[..., 3]
    ys, xs = np.nonzero(alpha > 8)
    if len(ys) == 0:
        return {"n": 0, "mean_rgb": (0, 0, 0), "h": 0, "w": 0}
    rgb = a[ys, xs, :3]
    return {"n": int(len(ys)), "mean_rgb": tuple(int(v) for v in rgb.mean(axis=0)),
            "h": int(ys.max() - ys.min() + 1), "w": int(xs.max() - xs.min() + 1)}


class _StubRenderer:
    """Just enough of EpisodeRenderer for op_dot: spec, tokens, text, stage-free drawing."""

    def __init__(self, tokens: dict):
        self.tokens = tokens
        self.spec = {"geo": {}}
        self.text = TS.TextStyles(TS.load_table(), look="satellite", tokens=tokens)


def _draw_dot(tokens: dict) -> Image.Image:
    img = Image.new("RGBA", (400, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ctx = {"scr": lambda p: (200.0, 120.0), "d": d, "box_around": lambda *a, **k: None,
           "pending": [], "t": 1.0}
    ER.op_dot(_StubRenderer(tokens), ctx, {"at": [0.0, 0.0], "color": "accent"})
    return img


def test_accent_rule_changes_rendered_pixels(tmp_path):
    base = SS.load()
    red = SS.load(_grammar_root(tmp_path, lambda d: d["families"]["visual"]["rules"]
                                ["visual.typography.accent_hex"].__setitem__("value", "#FF2D2D")))
    a, b = _draw_dot(base), _draw_dot(red)
    sa, sb = _ink_stats(a), _ink_stats(b)
    assert sa["n"] > 0 and sb["n"] > 0
    assert sa["mean_rgb"] != sb["mean_rgb"], "accent rule did not reach the drawn ink"
    assert sb["mean_rgb"][0] > sb["mean_rgb"][1]      # the flipped red really is redder
    assert base["accent_hex"] == "#FFC93C" and red["accent_hex"] == "#FF2D2D"


def test_label_size_table_changes_rendered_pixels():
    table = TS.load_table()
    small = TS.TextStyles(copy.deepcopy(table), look="satellite")
    big_tab = copy.deepcopy(table)
    kind = big_tab["looks"]["satellite"]["kinds"]["water_body"]
    kind["px"]["p50"] = float(kind["px"]["p50"]) * 2.0
    big = TS.TextStyles(big_tab, look="satellite")

    def render(ts):
        img = Image.new("RGBA", (900, 300), (0, 0, 0, 0))
        ts.draw(img, (450.0, 150.0), "RED SEA", "water_body")
        return img

    sa, sb = _ink_stats(render(small)), _ink_stats(render(big))
    assert sa["n"] > 0 and sb["n"] > 0
    assert sb["h"] > sa["h"] * 1.3, (sa, sb)


def test_appear_fade_rule_changes_entering_graphic_alpha(tmp_path):
    op = {"t0": 10.0, "t1": 12.0}
    t = 10.1
    fast = SS.load()
    slow = SS.load(_grammar_root(tmp_path, lambda d: d["families"]["motion"]["rules"]
                                 ["motion.appear_fade"]["value"].__setitem__("appear_fade_s", 0.9)))
    u_fast = ER._narr_ramp(op, t, default=float(fast["typography"]["appear_fade_s"]))
    u_slow = ER._narr_ramp(op, t, default=float(slow["typography"]["appear_fade_s"]))
    assert u_fast != u_slow
    # and the alpha really lands on the frame the label layer paints
    def render(u):
        img = Image.new("RGBA", (400, 160), (0, 0, 0, 0))
        TS.TextStyles(TS.load_table(), look="satellite", tokens=fast).draw(
            img, (200.0, 80.0), "HORMUZ", "water_body", alpha=u)
        return img
    a, b = _ink_stats(render(u_fast)), _ink_stats(render(u_slow))
    assert a["n"] != b["n"]


def test_audio_mix_rule_reaches_the_mix_tokens(tmp_path):
    """Audio has no frame: the proof is that the mixer reads the grammar value, not a copy."""
    base = SS.load()
    loud = SS.load(_grammar_root(tmp_path, lambda d: d["families"]["audio"]["rules"]
                                 ["audio.mix"]["value"].__setitem__("music_duck_db", -3.0)))
    assert base["audio"]["music_duck_db"] == -8.0
    assert loud["audio"]["music_duck_db"] == -3.0


def test_no_hand_copied_accent_rgb_left_in_the_renderer():
    """Six draw sites used to carry (255,201,60) literally; only the table may hold it now."""
    src = (HERE / "episode_render.py").read_text()
    assert "255, 201, 60" not in src
    assert "accent_rgba(" in src
