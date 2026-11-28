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

HERE = Path(__file__).resolve().parent
TABLE_PATH = HERE / "learned_asset_placement.json"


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
               deg: float | None = None) -> None:
        rec = {"id": aid, "type": typ, "t": round(float(t), 3),
               "nose_error_deg": None if nose_err_deg is None else round(float(nose_err_deg), 2),
               "px": round(float(px), 2), "mode": mode,
               "style_class": self.row(typ).get("style_class") or self.group["style_class"]}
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
