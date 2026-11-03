import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fc_bgm as BG


def test_ensure_synthesizes_loop75_b():
    path = "/workspace/next6/bgm/loop75-b.wav"
    if os.path.exists(path):
        os.remove(path)
    out = BG.ensure(path)
    assert os.path.exists(out)
    assert os.path.getsize(out) > 10000


def test_missing_unknown_preset_raises():
    import pytest

    with pytest.raises(FileNotFoundError, match="\\[bgm\\]"):
        BG.ensure("/tmp/not-a-real-bgm-track.xyz")
