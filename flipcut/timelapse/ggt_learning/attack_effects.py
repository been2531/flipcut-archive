#!/usr/bin/env python3
"""Attack display module: short tracer bursts and impact FX instead of a red vector.

The module is data-driven through ``learned_attack_effects.json``:

* the attacker class comes from the spec asset's sprite / keys (``type_keys``)
* a type's effect row gives dash length / width / colour / burst count / muzzle offset
* the type's impact row gives the flash lag and duration
* a type without a reference row uses its ``nearest_verified`` row and is reported as
  ``unresolved`` so the QC gate can show it — it is never replaced by a red pillar

Fleet *movement* is a separate gold heading arrow (``heading_arrow``) and never an
attack mark, as the reference does.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W, H = 1080, 1920
HERE = Path(__file__).resolve().parent
TABLE_PATH = HERE / "learned_attack_effects.json"


def load_table(path: Path | None = None) -> dict:
    return json.loads(Path(path or TABLE_PATH).read_text())


def _hash01(*parts) -> float:
    h = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(h[:4], "big") / 0xFFFFFFFF


class AttackEffects:
    def __init__(self, table: dict | None = None, asset_table: dict | None = None):
        self.t = table or load_table()
        self.asset_table = asset_table or {}
        self.records: list[dict] = []

    # ---- type resolution
    def type_for(self, sprite: str, keys: list[str] | None = None) -> str:
        hay = " ".join([str(sprite or "")] + [str(k) for k in (keys or [])]).lower()
        mapping = {k.lower(): v for k, v in (self.t.get("type_keys") or {}).items()}
        best, best_len = "none", 0
        for key, typ in mapping.items():
            if key and key in hay and len(key) > best_len:
                best, best_len = typ, len(key)
        return best

    def row(self, typ: str) -> tuple[str, dict, bool]:
        row = self.t["types"].get(typ) or self.t["types"]["none"]
        unresolved = False
        if row.get("status") in ("proposal", "no_reference") and row.get("nearest_verified"):
            base = self.t["types"].get(row["nearest_verified"]) or {}
            merged = dict(base)
            merged["effects"] = row.get("effects") or base.get("effects") or []
            merged["impact"] = row.get("impact") or base.get("impact") or {}
            merged["status"] = row.get("status")
            merged["nearest_verified"] = row.get("nearest_verified")
            unresolved = True
            return typ, merged, unresolved
        return typ, row, unresolved

    def effect(self, typ: str) -> dict:
        _typ, row, _u = self.row(typ)
        effs = row.get("effects") or []
        return effs[0] if effs else {}

    # ---- drawing
    def tracer_burst(self, ov: Image.Image, x0: float, y0: float, x1: float, y1: float,
                     typ: str, age: float, seed: int = 0, alpha: float = 1.0) -> list[tuple]:
        """Short dashes from the attacker's nose toward the target (not across the map)."""
        eff = self.effect(typ)
        if not eff or eff.get("kind") not in ("tracer", "short_trail", "wake_trail"):
            return []
        dx, dy = float(x1) - float(x0), float(y1) - float(y0)
        dist = math.hypot(dx, dy)
        if dist < 8.0 or alpha <= 0.01:
            return []
        ux, uy = dx / dist, dy / dist
        trail = eff.get("kind") in ("short_trail", "wake_trail")
        if trail:
            # trail behind the projectile (away from the target), not a vector at the target
            ux, uy = -ux, -uy
            dist = min(dist, 140.0)
        lens = eff.get("len_px") or {}
        widths = eff.get("width_px") or {}
        p50_len = float(lens.get("p50") or 18.0)
        p50_w = float(widths.get("p50") or 3.0)
        n_lo, n_hi = (eff.get("dashes_per_burst") or [2, 4])[:2]
        d = ImageDraw.Draw(ov)
        boxes = []
        fade = max(0.0, min(1.0, alpha))
        # burst envelope: grows in, then holds while the attacker closes in
        env = min(1.0, max(0.0, age / 0.12))
        for i in range(int(n_lo), int(n_hi) + 1):
            j = _hash01(seed, i, round(age, 2))
            ln = p50_len * (0.6 + 0.8 * j)
            span = max(6.0, dist - 6.0)
            step_px = min(p50_len * 0.9 + 4.0, max(5.0, span / max(1, int(n_hi))))
            off0 = 4.0 + i * step_px
            off0 += 3.0 * _hash01(seed, i, "o")
            if off0 >= span:
                off0 = max(2.0, span * (i / max(1, int(n_hi))))
            ln = min(ln, max(6.0, span - off0))
            seg = eff.get("burst_s") or 2.0
            cyc = ((age / max(0.4, seg)) + j) % 1.0
            vis = env * (1.0 - max(0.0, (cyc - 0.75) / 0.25)) if cyc > 0.75 else env
            if vis <= 0.02:
                continue
            a = off0
            b = min(dist, off0 + ln)
            if b <= a + 2:
                continue
            p0 = (x0 + ux * a, y0 + uy * a)
            p1 = (x0 + ux * b, y0 + uy * b)
            col = tuple(int(v) for v in (eff.get("body_rgb") or [200, 200, 160]))
            tip = _hex_rgb(eff.get("tip_hex") or "#FFF7DB")
            wpx = int(max(1, round(p50_w * (0.7 + 0.6 * j))))
            aa = int(255 * fade * vis)
            d.line([p0, p1], fill=col + (aa,), width=wpx)
            r = max(1.0, wpx * 0.9)
            d.ellipse((p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r), fill=tip + (min(255, aa + 20),))
            boxes.append((int(min(p0[0], p1[0]) - 4), int(min(p0[1], p1[1]) - 4),
                          int(max(p0[0], p1[0]) + 4), int(max(p0[1], p1[1]) + 4)))
        if boxes:
            ln = max(b[2] - b[0] for b in boxes)
            self.records.append({"kind": eff.get("kind"), "type": typ, "len_px": round(float(ln), 1),
                                 "width_px": round(p50_w, 1), "long_red": False, "age": round(age, 3)})
        return boxes

    def impact(self, ov: Image.Image, x: float, y: float, typ: str, age: float,
               explosions=None, bank=None, size: str = "small", rank: int = 0) -> list[tuple]:
        """Flash (procedural) then the existing explosion sequence; no long mark."""
        _typ, row, _u = self.row(typ)
        imp = row.get("impact") or self.t["impact"]
        out = []
        flash_s = float(self.t["impact"].get("flash_s") or 0.18)
        if 0.0 <= age <= 0.28:
            # brief muzzle-scale flash; the fireball itself is the explosion FX chain
            k = min(1.0, age / max(0.05, flash_s))
            r = 8.0 + 10.0 * math.sin(math.pi * k)
            a = int(170 * (1.0 - k))
            col = tuple(int(v) for v in self.t["impact"]["flash_rgb"])
            d = ImageDraw.Draw(ov)
            d.ellipse((x - r, y - r, x + r, y + r), fill=col + (a,))
            out.append((int(x - r), int(y - r), int(x + r), int(y + r)))
        if explosions is not None and bank is not None and age >= 0.0:
            for b in explosions.draw(ov, bank, x, y, age, size=size, rank=rank):
                out.append(b)
        return out

    def heading_arrow(self, ov: Image.Image, x: float, y: float, angle_deg: float, length_px: float,
                      draw_frac: float = 1.0, alpha: float = 1.0, outline: bool = True) -> tuple | None:
        """Gold movement arrow: width 10.5 px, length <= 30% of the frame, drawn on.

        ``outline=False`` drops the dark edge: over water the edge doubled the shaft width
        and read as a shadow instead of the reference's flat gold vector.
        """
        cfg = self.t["heading_arrow"]
        w = float(np.mean(cfg["shaft_width_px"]))
        L = min(float(length_px), cfg["len_frame_frac_max"] * W)
        if L < 12:
            return None
        L *= max(0.0, min(1.0, draw_frac))
        rad = math.radians(angle_deg)
        ux, uy = math.cos(rad), math.sin(rad)
        x1, y1 = x + ux * L, y + uy * L
        d = ImageDraw.Draw(ov)
        col = _hex_rgb(cfg["color_hex"][0]) + (int(230 * alpha),)
        edge = (20, 16, 8, int(200 * alpha))
        if outline:
            d.line([(x, y), (x1, y1)], fill=edge, width=int(w + 4))
        d.line([(x, y), (x1, y1)], fill=col, width=int(w))
        h = w * 1.6
        px, py = -uy, ux
        d.polygon([(x1 + ux * h * 1.2, y1 + uy * h * 1.2), (x1 + px * h, y1 + py * h),
                   (x1 - px * h, y1 - py * h)], fill=col)
        return (int(min(x, x1) - 12), int(min(y, y1) - 12), int(max(x, x1) + 12), int(max(y, y1) + 12))

    # ---- QC
    @staticmethod
    def red_long_strokes(frame_rgb: np.ndarray, max_len_px: float = 80.0) -> list[dict]:
        """Connected red, long and thin strokes in one frame (the forbidden mark)."""
        import cv2
        r, g, b = (frame_rgb[:, :, i].astype(np.int16) for i in range(3))
        mask = ((r - g > 70) & (r - b > 70)).astype(np.uint8)
        n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        out = []
        for i in range(1, n):
            x, y, w, h, area = stats[i]
            if area < 60:
                continue
            (cx, cy), (rw, rh), ang = cv2.minAreaRect(np.argwhere(lab == i)[:, ::-1].astype(np.float32))
            ln, wd = max(rw, rh), min(rw, rh)
            if ln > max_len_px and ln / max(1.0, wd) >= 3.0:
                out.append({"len_px": round(float(ln), 1), "width_px": round(float(wd), 1),
                            "aspect": round(float(ln / max(1.0, wd)), 2), "area": int(area)})
        return out


def _hex_rgb(s: str) -> tuple[int, int, int]:
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
