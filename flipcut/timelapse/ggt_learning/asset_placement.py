#!/usr/bin/env python3
"""Asset placement: single-unit sprites, nose = path tangent, learned scale, formation.

Driven by ``learned_asset_placement.json``. Replaces

* baked 3-unit packs (``unit_flying_missile_docu`` etc.) with their single-unit sprite
* the ``paste``/``composite`` calls that assume every PNG faces +X
* the per-spec ``design_px`` as the only scale signal (a 63 km missile at ident zoom)

Every moving unit gets ``native_heading_deg`` (measured from the PNG, or 0 when the
sprite faces +X) and is rotated so its nose follows the path tangent.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TABLE_PATH = HERE / "learned_asset_placement.json"


def sprite_axis_deg(img) -> tuple[float, float] | None:
    """Hull axis of one sprite, measured from its own alpha mask.

    Returns (axis_deg, aspect) in image coordinates (x right, y down, +X = 0 deg,
    clockwise positive), or None when the silhouette is too square for an axis to mean
    anything (a helicopter seen from above, a round icon).

    This replaces the hard-coded ``nose_error_deg = 0.0``: the gate now compares the axis
    the sprite actually has with the ``native_heading_deg`` the table claims, so a new or
    replaced PNG cannot pass the heading gate by being declared correct.
    """
    if img is None:
        return None
    a = np.asarray(img.convert("RGBA").getchannel("A"), dtype=np.uint8)
    ys, xs = np.nonzero(a > 40)
    if xs.size < 60:
        return None
    x = xs.astype(np.float64) - float(xs.mean())
    y = ys.astype(np.float64) - float(ys.mean())
    cxx, cyy, cxy = float((x * x).mean()), float((y * y).mean()), float((x * y).mean())
    theta = 0.5 * math.atan2(2.0 * cxy, cxx - cyy)
    lam1 = 0.5 * (cxx + cyy) + math.hypot(0.5 * (cxx - cyy), cxy)
    lam2 = 0.5 * (cxx + cyy) - math.hypot(0.5 * (cxx - cyy), cxy)
    aspect = math.sqrt(max(1e-9, lam1) / max(1e-9, lam2))
    if aspect < 1.6:
        return None
    deg = math.degrees(theta)
    # fold to (-90, 90]: the axis is undirected (bow vs stern is the table's job)
    while deg > 90.0:
        deg -= 180.0
    while deg <= -90.0:
        deg += 180.0
    return (deg, round(aspect, 2))


def axis_error_deg(measured_deg: float, declared_deg: float) -> float:
    """Angle between the sprite's measured axis and the table's declared nose."""
    d = (float(measured_deg) - float(declared_deg)) % 180.0
    return abs(((d + 90.0) % 180.0) - 90.0)


def wrap_signed_deg(deg: float) -> float:
    """Wrap to (-180, 180]."""
    d = (float(deg) + 180.0) % 360.0 - 180.0
    return 180.0 if d == -180.0 else d


def drawn_nose_deg(native_heading_deg: float, pil_rotate_deg: float) -> float:
    """Screen-space nose after a PIL ``Image.rotate``.

    ``native_heading_deg`` is the sprite's nose in image space (+X = 0, clockwise
    positive, same convention as ``sprite_axis_deg``). PIL's rotate is CCW, so the
    drawn nose is ``native - pil_rotate``.
    """
    return wrap_signed_deg(float(native_heading_deg) - float(pil_rotate_deg))


def path_tangent_deg(x0: float, y0: float, x1: float, y1: float,
                     min_px: float = 1.0) -> float | None:
    """Screen-space heading of a motion sample (atan2, y down). None if parked."""
    dx, dy = float(x1) - float(x0), float(y1) - float(y0)
    if math.hypot(dx, dy) < float(min_px):
        return None
    return math.degrees(math.atan2(dy, dx))


def heading_error_deg(drawn_nose: float, path_tangent: float) -> float:
    """Absolute directed error (degrees). A backward hull is 180, not 0.

    Unlike ``axis_error_deg`` this does not fold across 180°: the PNG principal
    axis is undirected, the drawn nose is not.
    """
    return abs(wrap_signed_deg(float(drawn_nose) - float(path_tangent)))


def heading_error_from_draw(native_heading_deg: float, pil_rotate_deg: float,
                            path_tangent_deg_: float) -> float:
    """Drawn nose (native heading + applied PIL rotation) vs the path tangent."""
    return heading_error_deg(
        drawn_nose_deg(native_heading_deg, pil_rotate_deg), path_tangent_deg_)


def pil_rotate_paste_ship(motion_angle_deg: float, native_heading_deg: float) -> float:
    """PIL degrees used by ``paste_ship_with_wake`` (angle_rad = motion - native)."""
    return -float(motion_angle_deg) + float(native_heading_deg)


def pil_rotate_tu95(motion_angle_deg: float, native_heading_deg: float,
                    bank_deg: float = 0.0) -> float:
    """PIL degrees used by ``FlightPose.composite`` when ``nose_deg`` is supplied."""
    return -float(motion_angle_deg) - float(native_heading_deg) + 0.25 * float(bank_deg)


def sprite_style(img, name: str = "") -> str | None:
    """Style class of one sprite, measured from its pixels (and its file name).

    The old gate compared a JSON field with itself: ``asset_placement`` copies
    ``style_class`` from the table and the gate read it back, so it passed while every
    hull drawn was ``*_photoreal_3d.png``. Two measurements now decide it:

    * a file named ``*photoreal*`` declares itself a rendered model;
    * otherwise the sprite's own surface decides: a rendered hull carries many distinct
      colours and a high edge density (container 112 colours / 0.237 edge, tanker
      112 / 0.336), an illustrated icon is flat (dominant colour >= 45 % and < 60
      colours: the fighter sprite 40 / 0.499), everything else is ``stylized_3d``.
    """
    base = str(name or "").split(":", 1)[-1].lower()
    named_photoreal = "photoreal" in base
    if img is None:
        return "photoreal_3d" if named_photoreal else None
    a = np.asarray(img.convert("RGBA"))
    mask = a[:, :, 3] > 40
    rgb = a[:, :, :3][mask]
    if rgb.size == 0:
        return "photoreal_3d" if named_photoreal else None
    q = (rgb // 32).astype(np.uint8)
    colors = len(np.unique(q.reshape(-1, 3), axis=0))
    vals, counts = np.unique(q.reshape(-1, 3), axis=0, return_counts=True)
    dominant = float(counts.max()) / max(1, len(rgb))
    g = np.asarray(img.convert("L"), dtype=np.float32)
    gx = np.abs(np.diff(g, axis=1))
    gy = np.abs(np.diff(g, axis=0))
    edge = float(np.mean(np.maximum(gx[:-1, :], gy[:, :-1]) > 18)) if g.shape[0] > 1 and g.shape[1] > 1 else 0.0
    if named_photoreal or (colors >= 90 and edge >= 0.15):
        return "photoreal_3d"
    if colors < 60 and dominant >= 0.45:
        return "flat_cartoon"
    return "stylized_3d"


def load_table(path: Path | None = None) -> dict:
    return json.loads(Path(path or TABLE_PATH).read_text())


class AssetPlacement:
    def __init__(self, table: dict | None = None, look: str = "satellite", frame_h: int = 1920):
        self.t = table or load_table()
        self.look = look if look in self.t["looks"] else "satellite"
        self.group = self.t["looks"][self.look]
        self.frame_h = frame_h
        self.records: list[dict] = []

    # ---- type / sprite
    def type_for(self, sprite: str, keys: list[str] | None = None) -> str:
        hay = " ".join([str(sprite or "")] + [str(k) for k in (keys or [])]).lower()
        best, best_len = "unknown", 0
        for name in self.t["types"]:
            if name == "unknown":
                continue
            for token in name.replace("_", " ").split() + [name]:
                if token and token in hay and len(token) > best_len:
                    best, best_len = name, len(token)
        if best == "unknown":
            for key, name in (("missile", "cruise_missile"), ("drone", "fpv_drone"),
                              ("fighter", "fighter"), ("bomber", "ww2_bomber"),
                              ("helicopter", "helicopter"), ("tank", "tank"),
                              ("artillery", "artillery"), ("submarine", "submarine"),
                              ("carrier", "carrier"), ("container", "container_ship"),
                              ("tanker", "tanker")):
                if key in hay:
                    return name
        return best

    def row(self, typ: str) -> dict:
        return self.t["types"].get(typ) or self.t["types"]["unknown"]

    def single_sprite(self, typ: str, sprite: str) -> str:
        """Prefer the single-unit PNG over a baked multi-unit pack."""
        row = self.row(typ)
        keys = row.get("sprite_keys") or []
        packs = row.get("baked_pack_keys") or []
        base = str(sprite or "")
        name = base.split(":", 1)[1] if ":" in base else base
        if name in packs and keys:
            prefix = "docu:" if base.startswith("docu:") else ""
            return prefix + keys[0]
        if name in keys:
            return base
        return base

    def nose(self, typ: str) -> float:
        return float(self.row(typ).get("native_heading_deg") or 0.0)

    def rotate_deg(self, typ: str, motion_angle_deg: float, bank_deg: float = 0.0) -> float:
        """PIL rotation (CCW) that makes the sprite's nose follow the motion vector."""
        return -float(motion_angle_deg) - self.nose(typ) + 0.25 * float(bank_deg)

    # ---- scale
    def scale_px(self, typ: str, design_px: float) -> float:
        row = self.row(typ)
        lo, hi = (row.get("scale_pct_fh") or [2.0, 5.0])[:2]
        lo_px, hi_px = float(lo) * self.frame_h / 100.0, float(hi) * self.frame_h / 100.0
        return float(min(max(float(design_px), lo_px), hi_px))

    def readable_px(self) -> float:
        return float(self.t["size"]["readable_px_min"])

    # ---- visibility (learned floors, per class and per zoom)
    def vis(self) -> dict:
        return self.t.get("visibility") or {}

    def screen_floor(self, typ: str, frame_w: int = 1080) -> float:
        """Smallest on-screen length this unit may have and still read.

        Two learned signals, whichever is larger: the reference's hull px band and its
        hull width share (%W). Values and their provenance live in
        ``learned_asset_placement.json -> visibility``.
        """
        v = self.vis()
        row = self.row(typ)
        klass = str(row.get("class") or "unknown")
        band = (v.get("floor_by_class") or {}).get(klass) or (v.get("floor_by_class") or {}).get("unknown") or {}
        floor = max(float(band.get("min_px") or self.readable_px()),
                    float(band.get("min_pct_w") or 0.0) * float(frame_w) / 100.0)
        over = (v.get("type_overrides") or {}).get(typ)
        # A per-type override is the authority for that type (a drone is a smaller thing than
        # a bomber); it is not a floor on top of the class value.
        return float(over) if over is not None else float(floor)

    def wide_weight(self, span_deg: float) -> float:
        """0 at the tight end of the zoom ladder, 1 once the shot is a wide pull-out."""
        z = self.vis().get("zoom") or {}
        lo = float(z.get("tight_span_deg") or 9.0)
        hi = float(z.get("wide_span_deg") or 45.0)
        if hi <= lo:
            return 1.0
        return max(0.0, min(1.0, (float(span_deg) - lo) / (hi - lo)))

    def visible_len(self, typ: str, design_px: float, span_deg: float | None = None,
                    frame_w: int = 1080) -> float:
        """Design size raised to the readable floor, with the wide-zoom bonus.

        Never shrinks a unit: the renderer's ident hero size passes through unchanged.
        """
        floor = self.screen_floor(typ, frame_w)
        z = self.vis().get("zoom") or {}
        bonus = float(z.get("wide_bonus") or 0.0)
        if span_deg is not None:
            floor *= 1.0 + bonus * self.wide_weight(span_deg)
        return float(max(float(design_px), floor))

    def separate(self) -> dict:
        return (self.vis().get("separate") or {})

    def flow(self) -> dict:
        return (self.vis().get("flow") or {})

    def formation(self, typ: str, center: tuple[float, float], angle_deg: float,
                  length_px: float) -> list[tuple[float, float]]:
        """Slot positions for the learned formation (single sprites, no baked layout)."""
        row = self.row(typ)
        f = row.get("formation") or {"pattern": "none", "count": 1, "spacing": 0.0, "jitter": 0.0}
        n = int(f.get("count") or 1)
        if n <= 1 or f.get("pattern") == "none":
            return [tuple(center)]
        spacing = float(f.get("spacing") or 0.0) * float(length_px)
        jitter = float(f.get("jitter") or 0.0) * float(length_px)
        rad = math.radians(angle_deg)
        ux, uy = math.cos(rad), math.sin(rad)
        px, py = -uy, ux
        pattern = f.get("pattern") or "line"
        slots: list[tuple[float, float]] = []
        if pattern.startswith("2-2"):
            rows = [2] * (n // 2) + ([n % 2] if n % 2 else [])
            row_i = 0
            for cnt in rows:
                for j in range(cnt):
                    along = -(row_i * 0.9) * spacing
                    across = (j - (cnt - 1) / 2.0) * spacing
                    slots.append((center[0] + ux * along + px * across, center[1] + uy * along + py * across))
                row_i += 1
        elif pattern == "2-2-1":
            for row_i, cnt in enumerate((2, 2, 1)):
                for j in range(cnt):
                    along = -(row_i * 0.9) * spacing
                    across = (j - (cnt - 1) / 2.0) * spacing
                    slots.append((center[0] + ux * along + px * across, center[1] + uy * along + py * across))
        else:
            for i in range(n):
                across = (i - (n - 1) / 2.0) * spacing
                slots.append((center[0] + px * across, center[1] + py * across))
        if jitter > 0:
            slots = [(x + jitter * math.sin(i * 2.399), y + jitter * math.cos(i * 2.399))
                     for i, (x, y) in enumerate(slots)]
        return slots[:n]

    # ---- checks
    def record(self, aid: str, typ: str, t: float, nose_err_deg: float | None, px: float,
               mode: str = "single", x: float | None = None, y: float | None = None,
               deg: float | None = None, sprite: str | None = None, span_deg: float | None = None,
               axis_px: tuple[float, float] | None = None, style_measured: str | None = None) -> None:
        rec = {"id": aid, "type": typ, "t": round(float(t), 3),
               "nose_error_deg": None if nose_err_deg is None else round(float(nose_err_deg), 2),
               "px": round(float(px), 2), "mode": mode,
               "style_class": self.row(typ).get("style_class") or self.group["style_class"]}
        if style_measured:
            rec["style_measured"] = str(style_measured)
        if sprite:
            # Which PNG was actually drawn: G-ASSET-SINGLEUNIT checks this against the
            # table's baked multi-unit packs instead of trusting a type name.
            rec["sprite"] = str(sprite)
        if span_deg is not None:
            # Camera span at draw time: the scale band (G-ASSET-SCALE) is zoom-aware.
            rec["span_deg"] = round(float(span_deg), 3)
        if axis_px is not None:
            rec["axis_deg"], rec["axis_aspect"] = round(float(axis_px[0]), 2), axis_px[1]
        if x is not None and y is not None:
            # Screen position of the drawn sprite: the visibility gates measure the rendered
            # frame at this point instead of re-deriving the camera transform.
            rec["x"], rec["y"] = round(float(x), 1), round(float(y), 1)
        if deg is not None:
            # Screen heading of the hull axis (degrees, y down): the contrast gate lays its
            # footprint mask along the hull instead of guessing a square.
            rec["deg"] = round(float(deg), 1)
        self.records.append(rec)

    def gate_summary(self) -> dict:
        errs = [abs(r["nose_error_deg"]) for r in self.records if r["nose_error_deg"] is not None]
        return {"n": len(self.records), "nose_p90": round(_p(errs, 90), 2) if errs else None,
                "nose_max": round(max(errs), 2) if errs else None,
                "unresolved": sorted({r["type"] for r in self.records if r["type"] == "unknown"}),
                "modes": sorted({r["mode"] for r in self.records})}


def _p(vals: list[float], q: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    i = min(len(s) - 1, int(round((q / 100.0) * (len(s) - 1))))
    return float(s[i])
