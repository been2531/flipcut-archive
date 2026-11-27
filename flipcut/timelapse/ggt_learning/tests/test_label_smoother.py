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
    # asset sits past the right edge: its bbox cannot be placed inside the frame within the
    # clamp budget, so nothing is drawn. (The old behaviour kept a record and slammed the
    # offset 300px left into the safe band - the v6/v7 text jump.)
    drawn = 0
    for i in range(12):
        ax, ay = 1280.0 + i, 1010.0
        recs = sm.place(i / 30.0, [{
            "id": "asia_container", "text": "CONTAINER SHIP", "ax": ax, "ay": ay,
            "kind": "callout", "pref_dx": 0, "pref_dy": -60, "follow": True, "font": font,
        }], asset_boxes=[])
        drawn += len(recs)
        for r in recs:
            assert abs(r["ox"]) <= tok["typography"]["anchor_drift_max_px"] + 1e-6
    assert drawn == 0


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



def test_step_path_idx_no_camera_teleport():
    """Path identity is the geo index: a screen-space camera shift must not
    snap the ship to the route tip."""
    geo = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0), (4.0, 0.0)]

    def scr_a(p):
        return (p[0] * 100.0, 900.0)

    def scr_b(p):
        # 400px camera pan, same geo
        return (p[0] * 100.0 + 400.0, 900.0)

    s, xy = M.step_path_idx(geo, 0.0, scr_a, cap_px=50.0, s_max=4.0)
    assert abs(s - 0.5) < 1e-6  # 50px / 100px per unit
    assert abs(xy[0] - 50.0) < 1e-6
    s2, xy2 = M.step_path_idx(geo, s, scr_b, cap_px=0.0, s_max=4.0)
    assert abs(s2 - s) < 1e-9
    assert abs(xy2[0] - (xy[0] + 400.0)) < 1e-6


def test_advance_along_does_not_teleport():
    path = [(0.0, 0.0), (100.0, 0.0), (200.0, 0.0)]
    # start 80px off the path; budget 10px — must close only 10px, not snap
    xy = M.advance_along(path, (0.0, 80.0), 10.0)
    assert abs(xy[0]) < 1e-6
    assert abs(xy[1] - 70.0) < 1e-6


def test_min_jerk_hop_first_step_is_small():
    tok = SS.load()
    sm = M.LabelSmoother(tok)
    font = _F()
    # The label's preferred spot is covered by an asset to its right: it may dodge at most
    # anchor_drift_max_px, and at most drift_px_per_frame per frame.
    sm.place(0.0, [{
        "id": "geo:RED SEA", "text": "RED SEA", "ax": 500, "ay": 900,
        "kind": "place", "pref_dx": 0, "pref_dy": 0, "follow": False, "font": font,
    }], asset_boxes=[])
    box = (520, 860, 760, 940)   # sits on the label's preferred position, clear to the left
    offs = []
    for i in range(12):
        recs = sm.place(i / 30.0, [{
            "id": "geo:RED SEA", "text": "RED SEA", "ax": 500, "ay": 900,
            "kind": "place", "pref_dx": 0, "pref_dy": 0, "follow": False, "font": font,
        }], asset_boxes=[box])
        assert recs, "label must still be drawn (a lane to the left is free)"
        offs.append((recs[0]["ox"], recs[0]["oy"]))
    steps = [((offs[i][0] - offs[i - 1][0]) ** 2 + (offs[i][1] - offs[i - 1][1]) ** 2) ** 0.5
             for i in range(1, len(offs))]
    assert max(steps) <= tok["typography"]["drift_px_per_frame"] + 1e-6
    assert max((o[0] ** 2 + o[1] ** 2) ** 0.5 for o in offs) <= tok["typography"]["anchor_drift_max_px"] + 1e-6



def test_geo_path_traveler_ident_on_hull():
    tok = SS.load()
    tr = M.GeoPathTraveler(tok, fps=30.0)
    geo = [(i * 0.5, 0.0) for i in range(40)]  # long path

    def scr(p):
        # path starts off the right edge and walks left into frame
        return (1400.0 - p[0] * 200.0, 900.0)

    # first steps: still off-screen at s~0 -> x=1400
    fr = tr.step("ship", geo, scr, 1.0, s_max=39)
    assert fr.phase == "approach"
    assert fr.visible is False
    # walk until visible
    t = 1.0
    seen = None
    for _ in range(200):
        t += 1 / 30
        fr = tr.step("ship", geo, scr, t, s_max=39)
        if fr.visible:
            seen = (t, fr)
            break
    assert seen is not None
    assert seen[1].phase == "ident"
    assert seen[1].cap == tok["motion"]["ident_speed_max_px_s"]
    # still ident just before hold ends
    fr2 = tr.step("ship", geo, scr, seen[0] + tok["motion"]["ident_hold_s"] - 0.05, s_max=39)
    assert fr2.phase == "ident"
    fr3 = tr.step("ship", geo, scr, seen[0] + tok["motion"]["ident_hold_s"] + 0.05, s_max=39)
    assert fr3.phase == "cruise"


def test_ident_callout_skips_offscreen_and_keys_per_asset():
    tok = SS.load()
    c = M.IdentCallouts(tok)
    assert c.request("ship", 2000, 900, "GALAXY LEADER", 1.0, 1.1,
                     follow_id="galaxy_tanker", proper_name="GALAXY LEADER") is None
    req = c.request("ship", 500, 900, "GALAXY LEADER", 1.0, 1.1,
                    follow_id="galaxy_tanker", proper_name="GALAXY LEADER")
    assert req is not None and req["id"] == "galaxy_tanker"
    assert req["text"] == "GALAXY LEADER"
    assert req["pref_dy"] == tok["typography"]["callout_dy"]
    req2 = c.request("ship", 600, 900, "GALAXY LEADER", 2.0, 2.1,
                     follow_id="other_ship", proper_name="GALAXY LEADER")
    assert req2 is not None and req2["id"] == "other_ship"


def test_ident_callout_rejects_generic_type_names():
    tok = SS.load()
    c = M.IdentCallouts(tok)
    for kind, tag in (("missile", "MISSILE"), ("drone", "DRONE"),
                      ("tanker", "TANKER"), ("container", "CONTAINER SHIP")):
        assert c.request(kind, 500, 900, tag, 1.0, 1.1, follow_id=kind) is None
        assert c.request(kind, 500, 900, tag, 1.0, 1.1, follow_id=kind, proper_name=tag) is None


def test_ident_hold_visible_extends_past_live_slot():
    tok = SS.load()
    hold = tok["motion"]["ident_hold_s"]
    assert M.ident_hold_visible(0.73, tok, in_live_slot=False) is True
    assert M.ident_hold_visible(hold + 0.12, tok, in_live_slot=False) is True
    assert M.ident_hold_visible(hold + 0.13, tok, in_live_slot=False) is False
    assert M.ident_hold_visible(hold + 0.13, tok, in_live_slot=True) is True



def test_in_frame_includes_caption_band():
    assert M.in_frame(540, 1500) is True
    assert M.on_screen(540, 1500) is False
    assert M.in_frame(2000, 900) is False


def test_callout_does_not_arm_off_frame():
    tok = SS.load()
    c = M.IdentCallouts(tok)
    # off-frame polls must not lock the hold clock
    for i in range(40):
        t = 5.2 + i / 30
        assert c.request("ship", 1312, 900, "EVER GIVEN", t, t,
                         follow_id="asia_container", proper_name="EVER GIVEN") is None
    # hull arrives later
    req = c.request("ship", 914, 1424, "EVER GIVEN", 14.73, 14.73,
                    follow_id="asia_container", proper_name="EVER GIVEN")
    assert req is not None
    assert req["text"] == "EVER GIVEN"
    assert c.done["asia_container"] == 14.73
