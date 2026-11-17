import json
import os
import sys

import struct
import wave

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fc_wordalign as WA


def test_proportional_fallback():
    words = WA.proportional("one two three", 3.0)
    assert len(words) == 3
    assert words[0][0] == 0.0
    assert words[-1][1] == 3.0


def test_merge_or_fallback(tmp_path):
    ep = tmp_path / "ep"
    tts = ep / "tts"
    tts.mkdir(parents=True)
    json.dump({"L01": "hello world"}, open(ep / "lines.json", "w"))
    sr = 48000
    wav = tts / "L01_c.wav"
    with wave.open(str(wav), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(struct.pack("<h", 0) * sr)
    out = WA.merge_or_fallback(str(ep))
    assert "L01" in out
    assert len(out["L01"]) == 2
