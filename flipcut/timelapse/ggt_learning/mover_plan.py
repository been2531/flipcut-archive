#!/usr/bin/env python3
"""Live movers in the camera framing (request §7.2-1(i)).

A hull that a beat draws on a route is *the* subject of that beat's sentence ("ships passing
through the strait", "they sailed around Africa"). P0 let the camera leave it behind: the hull
kept its path index, was simply not painted (``visible=False``, request §7.2-1(ii)) and
``G-ASSET-BEAT`` reported ``framed_out`` for b05/b05b/b06 - a beat whose own actor never
appeared in the shot.

This module answers one question at *plan* time, before a single frame is drawn:

    for every beat that draws a hull on a route, where on that route is the beat's subject,
    and which path index puts the hull there?

`camera_planner.build_event_camera_plan(..., movers=...)` unions that point into the beat's
framing bbox, so the camera's own framing computation includes the moving actor (the request's
option (i)). `episode_render._draw_ship` re-seats a hull only when it was *not painted in the
previous frame* - the viewer never sees the jump - and then lets the lane brake keep it inside
the shot for the rest of the beat.

Nothing here is episode-specific: the anchor is the route point nearest the beat's own subject
(``focus`` box, else the first camera event's box), for any route, any hull, any topic.
"""
from __future__ import annotations

import math
from typing import Any

import render_event_test as R


def densify(waypoints: list[list[float]]) -> list[tuple[float, float]]:
    """Same curve the renderer draws for a route (``episode_render._densify``)."""
    return R.smooth_catmull_rom([tuple(p) for p in waypoints], 14)


def route_polylines(spec: dict) -> dict[str, list[tuple[float, float]]]:
    return {name: densify((r or {}).get("waypoints") or [])
            for name, r in (spec.get("geo") or {}).get("routes", {}).items()}


def _center(box: list[float]) -> list[float]:
    return [(float(box[0]) + float(box[2])) / 2.0, (float(box[1]) + float(box[3])) / 2.0]


def beat_subject(scene_beat: dict[str, Any], hull_lonlat: list[float]) -> list[float]:
    """The point a beat is *about*: its focus box, else its first camera framing box.

    Both are the spec's own statement of the shot's subject, so the anchor follows the episode
    rather than a per-beat table in code.
    """
    focus = scene_beat.get("focus_bbox")
    if focus and len(focus) == 4:
        return _center(list(focus))
    for ev in scene_beat.get("events") or []:
        box = ev.get("bbox")
        if box and len(box) == 4:
            return _center(list(box))
    return [float(hull_lonlat[0]), float(hull_lonlat[1])]


def nearest_index(pts: list[tuple[float, float]], lon: float, lat: float) -> int:
    if not pts:
        return 0
    return min(range(len(pts)), key=lambda i: (pts[i][0] - lon) ** 2 + (pts[i][1] - lat) ** 2)


def plan(spec: dict, scene: dict, timing: dict) -> dict[str, Any]:
    """Per-beat live-mover anchors: ``{beat_id: {"hulls": [...], "bbox": [...]}}``.

    A hull is a *live mover* when a beat's ``route`` op names it (``ship:``) - the same
    definition ``G-ASSET-BEAT`` uses to decide a beat stages it.
    """
    routes = route_polylines(spec)
    assets = {a.get("id"): a for a in spec.get("assets") or []}
    scene_by_id = {b.get("beat_id"): b for b in scene.get("beats") or []}
    out: dict[str, Any] = {"beats": {}, "reseats": [], "unmeasured": False}
    for b in spec.get("beats") or []:
        bid = str(b.get("id"))
        hulls = []
        for op in b.get("ops") or []:
            if op.get("op") != "route" or not op.get("ship"):
                continue
            aid = str(op["ship"])
            name = str(op.get("route") or "")
            dense = routes.get(name) or []
            if not dense:
                continue
            src = assets.get(aid) or {}
            subject = beat_subject(scene_by_id.get(bid) or {}, list(src.get("lonlat") or [0.0, 0.0]))
            idx = nearest_index(dense, float(subject[0]), float(subject[1]))
            pt = [float(dense[idx][0]), float(dense[idx][1])]
            # Distance from the beat's subject to the route point that carries the hull: a
            # report value, so a route that never comes near the subject is visible as such.
            dist_deg = math.hypot(pt[0] - subject[0], pt[1] - subject[1])
            hulls.append({"asset": aid, "route": name, "idx": float(idx), "lonlat": pt,
                          "subject": subject, "anchor_deg_from_subject": round(dist_deg, 3)})
        if hulls:
            lons = [h["lonlat"][0] for h in hulls]
            lats = [h["lonlat"][1] for h in hulls]
            out["beats"][bid] = {"hulls": hulls,
                                 "bbox": [min(lons), min(lats), max(lons), max(lats)]}
            for h in hulls:
                out["reseats"].append({"beat": bid, "asset": h["asset"], "route": h["route"],
                                       "idx": h["idx"], "lonlat": h["lonlat"]})
    return out


def anchors_by_beat(plan_doc: dict[str, Any]) -> dict[str, dict[str, list[float]]]:
    """``{beat_id: {asset: [lon, lat]}}`` - the anchor as a *geographic point*.

    The renderer resolves it to an index on its own densified (water-snapped) route; shipping an
    index would mix two different densifications of the same waypoints.
    """
    out: dict[str, dict[str, list[float]]] = {}
    for bid, row in (plan_doc.get("beats") or {}).items():
        out[bid] = {h["asset"]: list(h["lonlat"]) for h in row.get("hulls") or []}
    return out


def camera_movers(plan_doc: dict[str, Any]) -> dict[str, list[float]]:
    """``{beat_id: [lon, lat]}`` for the camera planner's framing union."""
    return {bid: list(h["lonlat"]) for bid, row in (plan_doc.get("beats") or {}).items()
            for h in (row.get("hulls") or [])[:1]}


def merge_bbox(a: list[float], b: list[float]) -> list[float]:
    return [min(float(a[0]), float(b[0])), min(float(a[1]), float(b[1])),
            max(float(a[2]), float(b[2])), max(float(a[3]), float(b[3]))]
