from __future__ import annotations

import style_system as SS
import modules as M


class _F:
    def getbbox(self, text):
        return (0, 0, 8 * len(text), 20)


def test_follow_offset_stable_when_asset_moves():
    tok = SS.load()
    sm = M.LabelSmoother(tok)
    font = _F()
    traces = []
    # asset moves 6px/frame; preferred offset (0, -60)
    for i in range(20):
        ax, ay = 400 + i * 6.0, 900.0
        recs = sm.place(i / 30.0, [{
            "id": "asia_container", "text": "CONTAINER SHIP", "ax": ax, "ay": ay,
            "kind": "callout", "pref_dx": 0, "pref_dy": -60, "follow": True, "font": font,
        }], asset_boxes=[(int(ax - 40), int(ay - 20), int(ax + 40), int(ay + 20))])
        traces.append(recs[0])
    # after appear, offset p95 variation should be well under 2px
    ox = [r["ox"] for r in traces[5:]]
    oy = [r["oy"] for r in traces[5:]]
    import numpy as np
    dev = np.hypot(np.array(ox) - np.median(ox), np.array(oy) - np.median(oy))
    assert float(np.percentile(dev, 95)) <= 2.0
    # label stays locked to the asset (same-frame)
    for r in traces[5:]:
        assert abs((r["x"] - r["ax"]) - r["ox"]) < 0.01
        assert abs((r["y"] - r["ay"]) - r["oy"]) < 0.01


def test_path_u_ident_hold():
    tok = SS.load()
    u0 = M.path_u(0.5, 1.0, 6.0, tok)  # before start
    assert u0 == 0.0
    u_hold = M.path_u(1.5, 1.0, 6.0, tok)  # 0.5s into 1.0s hold
    assert 0.0 < u_hold <= tok["motion"]["ident_crawl_frac"]
    u_end = M.path_u(6.0, 1.0, 6.0, tok)
    assert u_end == 1.0


def test_follow_does_not_chase_offscreen_clamp():
    tok = SS.load()
    sm = M.LabelSmoother(tok)
    font = _F()
    # asset starts off the right edge; preferred offset (0, -60)
    offsets = []
    for i in range(12):
        ax, ay = 1280.0 + i, 1010.0
        recs = sm.place(i / 30.0, [{
            "id": "asia_container", "text": "CONTAINER SHIP", "ax": ax, "ay": ay,
            "kind": "callout", "pref_dx": 0, "pref_dy": -60, "follow": True, "font": font,
        }], asset_boxes=[])
        offsets.append((recs[0]["ox"], recs[0]["oy"]))
    # must stay near the preferred offset, not slam 300px left into the safe band
    assert max(abs(o[0]) for o in offsets[1:]) < 20
    assert all(abs(o[1] + 60) < 5 for o in offsets)


def test_ident_starts_when_visible():
    tok = SS.load()
    im = M.IdentMotion(tok)
    cap, phase = im.cap_for("ship", 1.0, visible=False)
    assert phase == "approach"
    cap, phase = im.cap_for("ship", 1.1, visible=True)
    assert phase == "ident"
    assert cap == tok["motion"]["ident_speed_max_px_s"]
    cap, phase = im.cap_for("ship", 1.1 + tok["motion"]["ident_hold_s"] + 0.05, visible=True)
    assert phase == "cruise"
