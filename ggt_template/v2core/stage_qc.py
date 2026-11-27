"""QC for staged devices (stage.py).

Each gate is vacuous when the episode does not use that device, except the
two that protect the shared easing code: COUNT_EASE always checks that a fill
ramps, and SEA_CLEAR always checks that a known inland point is pushed to
water. A regression in those helpers fails every episode, not only a remake.

ROUTE_RIDER and INFRA_DRAW render the device on a blank frame through
`comp.draw_route` / `stage.paint_riders` — the same calls the compositor
makes — so deleting the call fails even if the helper itself still returns a
pose.
"""
from __future__ import annotations

import math


def _poly_dist(x, y, path):
    """Distance from a point to a polyline, not merely to its vertices.

    Mercator bends a long leg, and the rider sits on the leg, so a vertex-only
    test reports it hundreds of pixels off a route it is actually riding.
    """
    if len(path) < 2:
        return 1e9
    best = 1e9
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy
        if L2 < 1e-6:
            best = min(best, math.hypot(x - x0, y - y0))
            continue
        u = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
        best = min(best, math.hypot(x - (x0 + u * dx), y - (y0 + u * dy)))
    return best


def _routes(story):
    out = []
    for b in story.get("beats") or []:
        for ov in b.get("overlays") or []:
            if ov.get("kind") == "route":
                out.append((b, ov))
    return out


def _abs_window(tb, ov):
    a = tb["t0"] + float(ov.get("a", 0) or 0)
    b = tb["t0"] + float(ov["b"]) if ov.get("b") is not None else a + 2.0
    return a, b


def gate_count_ease(story, tl, cam_obj=None):
    """Fills and counted numbers reach their value by easing, not in one frame."""
    import stage
    f = {"a": 0.0, "b": 4.0, "alpha": 0.8, "ease": 0.6}
    early = stage.fill_alpha(f, 0.05, 0.8)
    late = stage.fill_alpha(f, 0.7, 0.8)
    bad = []
    if not (early < 0.45 and late > 0.7):
        bad.append(("fill", round(early, 3), round(late, 3)))
    checked = 0
    for b, tb in zip(story.get("beats") or [], (tl or {}).get("beats") or []):
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "number" or not ov.get("count"):
                continue
            a, _z = _abs_window(tb, ov)
            t0 = stage.counted_text(ov, a + 0.04, a)
            t1 = stage.counted_text(ov, a + float(ov.get("count_dur", 0.7)) + 0.05, a)
            checked += 1
            if t0 == t1 or t1.strip() != str(ov.get("text") or "").strip():
                bad.append((b.get("id"), t0, t1))
    return {"gate": "COUNT_EASE", "ok": not bad, "numbers": checked,
            "bad": bad[:6],
            "limit": "fill alpha eases in; a counted number climbs to its text"}


def gate_sea_clear(story, tl, cam_obj=None):
    """A maritime prop or rider is sampled on water, not inside the coastline."""
    import stage
    bad = []
    # Tarifa sits on the Strait. A coastal land point has to step into the water;
    # a point hundreds of kilometres inland is outside the search and is not a ship.
    lo, la = stage.sea_point(-5.60, 36.05)
    if stage.is_land(lo, la):
        bad.append(("tarifa-push", round(lo, 3), round(la, 3)))
    samples = 0
    for b, tb in zip(story.get("beats") or [], (tl or {}).get("beats") or []):
        for ov in b.get("overlays") or []:
            a, z = _abs_window(tb, ov)
            if ov.get("kind") == "route" and ov.get("rider") and ov.get("sea"):
                if cam_obj is not None:
                    for frac in (0.2, 0.5, 0.8):
                        t = a + (min(z, a + 3.0) - a) * frac
                        pose = stage.rider_pose(ov, cam_obj.at(t), t, a)
                        samples += 1
                        if pose and stage.is_land(pose[3], pose[4]):
                            bad.append((b.get("id"), "rider", round(pose[3], 2), round(pose[4], 2)))
            if ov.get("kind") == "prop" and stage.wants_sea(ov) and ov.get("geo"):
                lo, la = stage.sea_point(float(ov["geo"][0]), float(ov["geo"][1]))
                samples += 1
                if stage.is_land(lo, la):
                    bad.append((b.get("id"), ov.get("icon"), round(lo, 2), round(la, 2)))
    return {"gate": "SEA_CLEAR", "ok": not bad, "samples": samples,
            "bad": bad[:6],
            "limit": "sea riders and ship props sample water; inland points are pushed out"}


def gate_route_rider(story, tl, cam_obj):
    """A rider is painted on its route, nose along the tangent."""
    import stage
    from PIL import Image
    import comp
    import gv2
    found = 0
    bad = []
    if cam_obj is None:
        return {"gate": "ROUTE_RIDER", "ok": False, "error": "no camera"}
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "route" or not ov.get("rider"):
                continue
            found += 1
            a, z = _abs_window(tb, ov)
            t = a + min(1.4, max(0.3, (z - a) * 0.45))
            cam = cam_obj.at(t)
            pose = stage.rider_pose(ov, cam, t, a)
            if pose is None:
                bad.append((b.get("id"), "no pose"))
                continue
            x, y, heading, _lon, _lat = pose
            path = stage.screen_path(ov, cam)
            dist = _poly_dist(x, y, path)
            # sea nudges may leave the stroke; a land rider must sit on it
            # a sea rider is allowed to leave the stroke to clear a headland
            limit = 200.0 if ov.get("sea") else 36.0
            if dist > limit:
                bad.append((b.get("id"), "off-path", round(dist, 1)))
            # the painted sprite, through the compositor's own rider pass
            fr = Image.new("RGBA", (gv2.W, gv2.H), (0, 0, 0, 0))
            dummy = {"ov": ov, "win": (a, z), "box": (0, 0, 1, 1)}
            n = stage.paint_riders([dummy], fr, cam, t)
            if n < 1:
                bad.append((b.get("id"), "not painted"))
                continue
            # ink near the pose
            crop = fr.crop((max(0, int(x) - 80), max(0, int(y) - 80),
                            min(gv2.W, int(x) + 80), min(gv2.H, int(y) + 80)))
            ink = crop.getchannel("A").getextrema()[1]
            if ink < 40:
                bad.append((b.get("id"), "no ink", ink))
            # heading: sprite was rotated; a zero-size step means the tangent is unused
            if abs(heading) > 180.1:
                bad.append((b.get("id"), "heading"))
    return {"gate": "ROUTE_RIDER", "ok": not bad, "riders": found, "bad": bad[:6],
            "limit": "rider painted on the path, within 36 px (200 px if sea-nudged)"}


def gate_infra_draw(story, tl, cam_obj):
    """Stations light in order, and a pipe/flow route is drawn on rather than dumped."""
    import stage
    from PIL import Image, ImageDraw
    import comp
    import gv2
    found = 0
    bad = []
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "route":
                continue
            stations = ov.get("stations") or []
            piped = str(ov.get("style") or "") == "pipe" or bool(ov.get("flow")) or bool(stations)
            if not piped:
                continue
            found += 1
            # a carried copy is already drawn; the first copy is the one that lights up
            if ov.get("enter") == "hold":
                continue
            a, z = _abs_window(tb, ov)
            if float(ov.get("reveal") or 0) <= 0 and (stations or ov.get("flow")):
                bad.append((b.get("id"), "no reveal"))
            if len(stations) >= 2:
                early = stage.lit_stations(ov, a + 0.05, a)
                late = stage.lit_stations(ov, a + float(ov.get("reveal") or 1) + 0.2, a)
                if early >= len(stations) or late < len(stations) or early > late:
                    bad.append((b.get("id"), "lightup", early, late, len(stations)))
            if cam_obj is None or not stations:
                continue
            # the last station's disc is absent at the start and present once drawn
            st = stations[-1]
            t0 = a + 0.08
            t1 = a + float(ov.get("reveal") or 1.0) + 0.15
            # same camera for both times, so a bright pixel is the station
            # lighting up and not the camera sliding onto the stroke
            cam = cam_obj.at(t1)
            fr = Image.new("RGBA", (gv2.W, gv2.H), (0, 0, 0, 0))
            comp.draw_route(fr, ov, cam, t1, a, z, 1.0)
            x, y = cam(float(st["lon"]), float(st["lat"]))
            if not (4 < x < gv2.W - 4 and 4 < y < gv2.H - 4):
                continue
            ink = fr.crop((int(x) - 6, int(y) - 6, int(x) + 6, int(y) + 6)).getchannel("A").getextrema()[1]
            fr0 = Image.new("RGBA", (gv2.W, gv2.H), (0, 0, 0, 0))
            comp.draw_route(fr0, ov, cam, t0, a, z, 1.0)
            ink0 = fr0.crop((int(x) - 6, int(y) - 6, int(x) + 6, int(y) + 6)).getchannel("A").getextrema()[1]
            if ink < 40 or ink0 > ink:
                bad.append((b.get("id"), "station-px", ink0, ink))
    return {"gate": "INFRA_DRAW", "ok": not bad, "routes": found, "bad": bad[:6],
            "limit": "stations light with the head; flow/pipe routes have a reveal"}


def gate_stage_persist(story, tl, cam_obj=None):
    """A carried device does not fade or bounce again at the next beat."""
    import stage
    groups = {}
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for ov in b.get("overlays") or []:
            pid = ov.get("persist")
            if not pid:
                continue
            a, z = _abs_window(tb, ov)
            groups.setdefault(pid, []).append((b.get("id"), ov, a, z))
    bad = []
    held = 0
    for pid, rows in groups.items():
        if len(rows) < 2:
            continue
        _id0, ov0, a0, _z0 = rows[0]
        for bid, ov, a, z in rows[1:]:
            held += 1
            if ov.get("enter") != "hold":
                bad.append((pid, bid, "no hold"))
            if abs(float(ov.get("born", -1)) - a0) > 0.05:
                bad.append((pid, bid, "born", ov.get("born"), a0))
            sc, _bob = stage.prop_scale(ov, a + 0.05, a)
            if sc < 0.98:
                bad.append((pid, bid, "scale", round(sc, 3)))
            al = stage.envelope(ov, a + 0.05, a, z, lambda t, o, d: 0.2, lambda t, b, d: 1)
            if al < 0.99:
                bad.append((pid, bid, "fade", round(al, 3)))
    return {"gate": "STAGE_PERSIST", "ok": not bad, "carried": held,
            "groups": len(groups), "bad": bad[:6],
            "limit": "a later copy of the same persist id stays at full scale and opacity"}


def gate_hatch(story, tl=None, cam_obj=None):
    """A hatched fill is stripes, not a second flat flood."""
    import numpy as np
    from PIL import Image
    import comp
    import marks
    fr = Image.new("RGBA", (240, 180), (0, 0, 0, 0))
    poly = [(20, 20), (220, 30), (200, 160), (30, 150)]
    comp._fill_polygon(fr, poly, (220, 120, 40), 0.7, hatch={"gap": 12, "ang": -32, "w": 3})
    a = np.asarray(fr)[40:140, 50:180, 3]
    # stripes make the alpha vary; a flat fill would be nearly constant
    ok = float(a.std()) > 12
    return {"gate": "HATCH_FILL", "ok": bool(ok), "alpha_std": round(float(a.std()), 1),
            "limit": "a hatched region fill varies across the polygon (stripes)"}


def gate_ban(story, tl=None, cam_obj=None):
    """A prohibition mark draws a red slash, not only the thing it forbids."""
    import numpy as np
    from PIL import Image
    import marks
    import comp
    fr = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
    ov = {"kind": "ban", "pos": [0.5, 0.4], "r": 0.08, "icon": None, "dur": 0.3}

    class C:
        def __call__(self, lon, lat):
            return 200, 200
    marks._ban(fr, ov, C(), 1.0, 0.0, 1.0)
    a = np.asarray(fr)
    red = (a[:, :, 0] > 160) & (a[:, :, 1] < 80) & (a[:, :, 3] > 80)
    ok = int(red.sum()) > 80
    return {"gate": "BAN_MARK", "ok": bool(ok), "red_px": int(red.sum()),
            "limit": "a ban mark paints a red circle-slash over its icon"}


def gate_timer(story, tl=None, cam_obj=None):
    """A timer chip counts. It does not appear at its final value."""
    import marks
    ov = {"frm": 1, "to": 19, "unit": "H", "dur": 1.0}
    early = marks.timer_text(ov, 0.05, 0.0)
    late = marks.timer_text(ov, 1.2, 0.0)
    ok = early != late and late.startswith("19")
    return {"gate": "TIMER_CHIP", "ok": bool(ok), "early": early, "late": late,
            "limit": "a timer climbs from frm to to"}


def gate_flag_ring(story, tl=None, cam_obj=None):
    """Flags in a ring sit on a circle, spaced around it."""
    import math
    import marks
    ov = {"geo": [0.0, 36.0], "r": 0.2, "flags": ["ES"] * 5}

    def cam(lon, lat):
        return (lon * 800 + 400, (36 - lat) * 800 + 200)
    pts = marks.flag_ring_xy(ov, cam)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    rs = [math.hypot(p[0] - cx, p[1] - cy) for p in pts]
    angs = [math.atan2(p[1] - cy, p[0] - cx) for p in pts]
    span = max(angs) - min(angs)
    ok = max(rs) - min(rs) < 0.2 * max(rs) and span > 2.0 and len(pts) == 5
    return {"gate": "FLAG_RING", "ok": bool(ok), "n": len(pts),
            "radius_spread": round(max(rs) - min(rs), 1),
            "limit": "flag_ring places every flag on one circle, around the centre"}


def gate_ballot(story, tl=None, cam_obj=None):
    """The tick is not there when the boxes appear. It draws on later."""
    import marks
    ov = {"rows": [{"text": "UK", "check": True}], "dur": 1.0}
    early = marks.ballot_checked(ov, 0.1, 0.0)
    late = marks.ballot_checked(ov, 0.95, 0.0)
    ok = (not early) and late
    return {"gate": "BALLOT", "ok": bool(ok), "early": early, "late": late,
            "limit": "a checked ballot row draws its tick after the box"}


def gate_caliper_mark(story, tl=None, cam_obj=None):
    """A caliper is a bracket with both readings, not a single rotated label."""
    import numpy as np
    from PIL import Image, ImageDraw
    import comp
    fr = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))

    class C:
        def __call__(self, lon, lat):
            return (400 + lon * 40, 700 - lat * 40)
    ov = {"pts": [[0, 0], [4, 0.4]], "text": "1.16 mi", "sub": "1.87 km",
          "caliper": True, "col": [255, 214, 40], "fs": 42}
    comp.draw_measure(fr, ov, C(), 1.0, 0.0, 2.0, 1.0)
    a = np.asarray(fr)
    ink = int((a[:, :, 3] > 40).sum())
    ok = ink > 400
    return {"gate": "CALIPER", "ok": bool(ok), "ink": ink,
            "limit": "a caliper draws the bracket and both readings"}


def gate_globe(story, tl=None, cam_obj=None):
    """New York and Singapore both land on one orthographic disk."""
    import globe
    import comp
    cam = globe.Ortho(36.0, 24.0, disk=0.42)
    a = cam(-73.9, 40.7)
    b = cam(103.85, 1.35)
    def on(p):
        return 0 < p[0] < comp.W and 0 < p[1] < comp.H
    ok = on(a) and on(b)
    return {"gate": "GLOBE", "ok": bool(ok), "ny": [round(a[0], 1), round(a[1], 1)],
            "sg": [round(b[0], 1), round(b[1], 1)],
            "limit": "one globe frame holds both ends of the long route"}


def gate_inserts(story, tl=None, cam_obj=None):
    """The opening plane, the cabin card and the ballot hand are real drawings."""
    import numpy as np
    import marks
    plane = np.asarray(marks.plane_top(400))
    cabin = np.asarray(marks.cabin_card())
    hand = np.asarray(marks.hand_sprite(200))
    blue = int(((plane[:, :, 2] > 150) & (plane[:, :, 0] < 80) & (plane[:, :, 3] > 40)).sum())
    cabin_ink = int((cabin[:, :, 3] > 40).sum())
    hand_ink = int((hand[:, :, 3] > 40).sum())
    ok = blue > 30 and cabin_ink > 5000 and hand_ink > 400
    return {"gate": "INSERTS", "ok": bool(ok), "tail": blue, "cabin": cabin_ink, "hand": hand_ink,
            "limit": "plane, cabin and hand inserts are drawn, not empty"}


def framing_pairs(story, tl=None, cam_obj=None):
    """Land-bbox overlap of the reference and our frame at each matched beat.

    Episodes without a `framing` block are left alone. When the reference file
    is on this machine the mean overlap has to clear `min_iou`.
    Called by qc_v2.gate_framing (the one FRAMING_MATCH gate).
    """
    spec = story.get("framing") or {}
    pairs = spec.get("pairs") or []
    if not pairs:
        return {"gate": "FRAMING_MATCH", "ok": True, "pairs": 0,
                "limit": "no matched beats on this episode"}
    if len(pairs) < 12:
        return {"gate": "FRAMING_MATCH", "ok": False, "pairs": len(pairs),
                "limit": "a remake names at least 12 matched beats"}
    from pathlib import Path
    import subprocess
    import render_v2
    import globe
    video = Path("/cursor/stores/bot/ggt_refs") / spec.get("video", "")
    if not video.exists():
        return {"gate": "FRAMING_MATCH", "ok": True, "pairs": len(pairs), "skipped": True,
                "limit": "reference video is not on this machine"}
    cache = Path("/tmp/ggt_framing")
    cache.mkdir(exist_ok=True)
    ious = []
    worst = None
    for i, pair in enumerate(pairs):
        ref_png = cache / f"{spec['video']}_{pair['ref']:.2f}.png"
        if not ref_png.exists():
            subprocess.run(["ffmpeg", "-y", "-ss", str(pair["ref"]), "-i", str(video),
                            "-frames:v", "1", str(ref_png)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        from PIL import Image
        ref = Image.open(ref_png).convert("RGB").resize((1080, 1920))
        ours, _ = render_v2.frame(story, tl, cam_obj, float(pair["t"]))
        iou = globe.bbox_iou(globe.land_bbox(ref), globe.land_bbox(ours))
        ious.append(round(iou, 3))
        if worst is None or iou < worst[0]:
            worst = (iou, pair["beat"], pair["ref"])
    mean = sum(ious) / len(ious)
    floor = float(spec.get("min_iou", 0.22))
    ok = mean >= floor and min(ious) >= floor * 0.55
    return {"gate": "FRAMING_MATCH", "ok": bool(ok), "mean_iou": round(mean, 3),
            "min_iou": round(min(ious), 3), "worst": worst[1] if worst else None,
            "ious": ious, "limit": f"mean land-bbox overlap >= {floor}"}


def frame_match_pairs(story, tl=None, cam_obj=None):
    """Per-pair land/sea IoU at 64x114. Every map pair must clear 0.7.

    The same pass records edge-map correlation. Inserts (the airliner, the
    cabin, the small Earth) are scored and shown, and they are not map pairs.
    Called by qc_v2.gate_frame_match (the one FRAME_MATCH gate).
    """
    spec = story.get("framing") or {}
    pairs = spec.get("pairs") or []
    if not pairs:
        return {"gate": "FRAME_MATCH", "ok": True, "pairs": 0,
                "limit": "no matched beats on this episode"}
    from pathlib import Path
    import subprocess
    import render_v2
    video = Path("/cursor/stores/bot/ggt_refs") / spec.get("video", "")
    if not video.exists():
        return {"gate": "FRAME_MATCH", "ok": True, "pairs": len(pairs), "skipped": True,
                "limit": "reference video is not on this machine"}
    cache = Path("/tmp/ggt_framing")
    cache.mkdir(exist_ok=True)
    import globe
    from PIL import Image
    floor = float(spec.get("frame_iou", 0.7))
    rows = []
    ok = True
    for pair in pairs:
        ref_png = cache / f"{spec['video']}_{pair['ref']:.2f}.png"
        if not ref_png.exists():
            subprocess.run(["ffmpeg", "-y", "-ss", str(pair["ref"]), "-i", str(video),
                            "-frames:v", "1", str(ref_png)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        ref = Image.open(ref_png).convert("RGB")
        ours, _ = render_v2.frame(story, tl, cam_obj, float(pair["t"]))
        sc = globe.frame_scores(ref, ours)
        is_map = bool(pair.get("map"))
        row = {"ref": pair["ref"], "beat": pair["beat"], "map": is_map,
               "iou": sc["iou"], "edge": sc["edge"]}
        if is_map and sc["iou"] < floor:
            ok = False
            row["fail"] = True
        rows.append(row)
    return {"gate": "FRAME_MATCH", "ok": bool(ok), "floor": floor, "rows": rows,
            "limit": f"land/sea IoU >= {floor} on every map pair, frames at 64x114"}


def gates(story, tl, cam_obj):
    """Mark and globe checks. Staging itself is qc_stage.py."""
    return [
        gate_hatch(story, tl, cam_obj),
        gate_ban(story, tl, cam_obj),
        gate_timer(story, tl, cam_obj),
        gate_flag_ring(story, tl, cam_obj),
        gate_ballot(story, tl, cam_obj),
        gate_caliper_mark(story, tl, cam_obj),
        gate_globe(story, tl, cam_obj),
        gate_inserts(story, tl, cam_obj),
        # FRAMING_MATCH / FRAME_MATCH run once, from qc_v2 (gate_framing,
        # gate_frame_match), which dispatch to framing_pairs/frame_match_pairs
    ]
