"""NUMBER_CLEAR: a big number cartouche never sits on a hero line or a prop.

By-eye review of hormuz_bypass (2026-11-17): `8.1M b/d`, `5.1M b/d` and
`6.3M b/d` were authored at a fixed screen `pos` and the camera then framed
the tanker lane / tankers right under them. The layout planner only resolves
box-vs-box conflicts and never sees route polylines, so nothing moved them.

* `pass_number_clear` (story compiler, after props): for every screen-anchored
  `number` it tries a short list of top-band positions and keeps the one whose
  glyph box is crossed by the fewest route samples and covered least by props,
  replayed on the real camera and layout. Authored `geo` numbers are left alone.
* `gate_number_clear` (QC): 4 Hz replay; any route sample inside a number's
  padded box, or prop overlap > 2 % of its box, fails.
"""
from __future__ import annotations

import math

CANDS_Y = (0.14, 0.09, 0.19, 0.24, 0.30, 0.38, 0.47, 0.56, 0.62)
CANDS_X = (0.5, 0.34, 0.66)
PAD = 14          # px: half the hero line core (22 px) + a hair
NUM_KINDS = ("number",)


def _route_pts(ov, cam, step=6.0):
    pts = [cam(float(p[0]), float(p[1])) for p in ov.get("pts") or []]
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    if pts:
        out.append(pts[-1])
    return out


def _frame(story, tl, cam_obj, t):
    import comp
    comp.ensure_plan(story, tl, cam_obj)
    cam = cam_obj.at(t)
    items = comp.collect(story, tl, cam, t)
    comp.layout(items, cam, t)
    return cam, items


def _hits_at(story, tl, cam_obj, t, only=None):
    """[(number ov, route samples inside, prop overlap share)] at t."""
    cam, items = _frame(story, tl, cam_obj, t)
    nums = [it for it in items if it["ov"].get("kind") in NUM_KINDS and it.get("box")
            and (only is None or it["ov"] is only)]
    if not nums:
        return []
    routes = [it["ov"] for it in items if it["ov"].get("kind") == "route"]
    props = [it["box"] for it in items if it["ov"].get("kind") in ("prop", "crowd") and it.get("box")]
    rpts = [p for ov in routes for p in _route_pts(ov, cam)]
    out = []
    for it in nums:
        x0, y0, x1, y1 = it["box"]
        bx = (x0 - PAD, y0 - PAD, x1 + PAD, y1 + PAD)
        n_r = sum(1 for x, y in rpts if bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3])
        area = max(1.0, (x1 - x0) * (y1 - y0))
        cov = 0.0
        for px0, py0, px1, py1 in props:
            ix = max(0.0, min(x1, px1) - max(x0, px0))
            iy = max(0.0, min(y1, py1) - max(y0, py0))
            cov += ix * iy / area
        out.append((it, n_r, round(cov, 3)))
    return out


def _reset():
    try:
        import comp
        comp._PLAN_FOR = None
    except Exception:                                             # noqa: BLE001
        pass


def pass_number_clear(story, tl, log):
    try:
        import render_v2
    except Exception as e:                                        # noqa: BLE001
        log.append({"rule": "number_clear:skipped", "why": str(e)[:120]})
        return
    try:
        for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
            for ov in b.get("overlays") or []:
                if ov.get("kind") not in NUM_KINDS or ov.get("geo") or ov.get("lonlat"):
                    continue
                if ov.get("pin"):          # author says: this exact spot
                    continue
                try:
                    import comp as _c
                    if _c.is_header(ov):     # the header's seat is the design
                        continue
                except Exception:                                 # noqa: BLE001
                    pass
                a = tb["t0"] + float(ov.get("a", 0))
                z = tb["t0"] + float(ov.get("b", a - tb["t0"] + 2.0))
                ts = [a + (z - a) * f for f in (0.04, 0.2, 0.4, 0.6, 0.8, 0.96)]
                orig = list(ov.get("pos") or [0.5, 0.22])
                cands = [tuple(orig)] + [(x, y) for y in CANDS_Y for x in CANDS_X
                                         if (x, y) != tuple(orig)]
                best = None
                for c in cands:
                    ov["pos"] = [c[0], c[1]]
                    _reset()
                    cam_obj = render_v2.build_camera(story, tl)
                    tot_r, tot_p, edge = 0, 0.0, 0
                    for t in ts:
                        for _it, n_r, cov in _hits_at(story, tl, cam_obj, t, only=ov):
                            tot_r += n_r
                            tot_p += cov
                            x0,y0,x1,y1 = _it["box"]
                            edge += x0 < 20 or x1 > 1060 or y0 < 20 or y1 > 1250
                    # distance from the authored spot breaks ties: stay put if clear
                    score = (edge > 0 or tot_r > 0 or tot_p > 0.005, 1000 * edge + tot_r + 80 * tot_p,
                             abs(c[0] - orig[0]) + abs(c[1] - orig[1]))
                    if best is None or score < best[0]:
                        best = (score, c)
                    if not score[0] and c == tuple(orig):
                        break
                ov["pos"] = [best[1][0], best[1][1]]
                if tuple(ov["pos"]) != tuple(orig):
                    log.append({"rule": "number_clear", "beat": b["id"], "text": ov.get("text"),
                                "from": orig, "to": ov["pos"], "residual": best[0][1]})
    finally:
        _reset()


def gate_number_clear(story, tl, cam_obj, hz=4.0):
    bad = []
    n = 0
    t = 0.0
    seen = set()
    try:
        while t < tl["total"]:
            for it, n_r, cov in _hits_at(story, tl, cam_obj, t):
                seen.add(id(it["ov"]))
                if n_r > 0 or cov > 0.02:
                    bad.append((round(t, 2), it["ov"].get("text"), n_r, cov))
            t += 1.0 / hz
            n += 1
    finally:
        _reset()
    return {"gate": "NUMBER_CLEAR", "ok": not bad, "numbers": len(seen), "samples": n,
            "bad": bad[:8], "limit": f"0 route samples inside number box (+{PAD}px), prop cover <= 2 %"}
