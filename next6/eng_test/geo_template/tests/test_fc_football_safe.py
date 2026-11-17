import os
import sys

TPL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TPL)
import fc_football_safe as FB


def test_football_tag_triggers_audit():
    spec = {"tags": ["football"], "actors": [{"type": "HeroShipFX", "kw": {"card": {"file": "fifa_logo.png"}}}]}
    ok, msgs = FB.audit(spec, "")
    assert not ok
    assert any("fifa" in m.lower() for m in msgs)


def test_non_football_skips():
    ok, msgs = FB.audit({"tags": ["geo"], "actors": []}, "")
    assert ok
