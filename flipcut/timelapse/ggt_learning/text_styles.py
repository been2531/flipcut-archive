#!/usr/bin/env python3
"""Text typography for non-caption text, driven by ``learned_text_styles.json``.

What this replaces
  * ``episode_render.py``'s string comparison (``primary in ("HOUTHIS", ...)``)
  * ``YELLOW`` / ``WHITE`` / ``stroke_px`` / ``shadow_r`` / Anton sizes as constants
  * one style for every place name (all white ALL-CAPS Inter 800)

Every drawn string now carries a ``kind`` (country / water_body / place / event_title /
quantity / count / year / date / percent / micro_label) resolved from the spec text and
the classifier data, and gets its font, case, fill, outline, shadow, size, tilt and
dwell from the look group the selector picked (satellite for modern_geo_route).
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw

import ggt_env as GE

W, H = 1080, 1920
HERE = Path(__file__).resolve().parent
TABLE_PATH = HERE / "learned_text_styles.json"
CAP_RATIO = {"inter": 0.72, "anton": 0.72, "dejavu_serif_bold": 0.70, "sans": 0.72}


def load_table(path: Path | None = None) -> dict:
    return json.loads(Path(path or TABLE_PATH).read_text())


def _hex(s: str) -> tuple[int, int, int, int]:
    if not s:
        return (255, 255, 255, 0)
    s = s.lstrip("#")
    if len(s) == 8:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4, 6))
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def _title(text: str) -> str:
    """Title Case that keeps short function words lower and keeps acronyms."""
    small = {"of", "the", "and", "de", "del", "el", "la", "le", "du", "van", "von", "al"}
    words = []
    for i, w in enumerate(str(text).split()):
        if w.isupper() and len(w) <= 5 and not w.isalpha():
            words.append(w)
        elif w.lower() in small and i > 0:
            words.append(w.lower())
        elif w.isupper() and len(w) <= 4:
            words.append(w)  # acronyms stay (SEA / CANAL / USA)
        else:
            words.append(w[:1].upper() + w[1:].lower() if w.isalpha() else w)
    return " ".join(words)


class TextStyles:
    def __init__(self, table: dict | None = None, look: str = "satellite", tokens: dict | None = None):
        self.t = table or load_table()
        self.tokens = tokens or {}
        self.look = look if look in self.t["looks"] else "satellite"
        self.group = self.t["looks"][self.look]
        self.classifier = self.t["classifier"]
        self._fonts: dict[tuple, object] = {}
        self.countries = self._country_names()
        self.records: list[dict] = []

    # ---- look / episode type
    @classmethod
    def for_episode(cls, episode_type: str, table: dict | None = None, tokens: dict | None = None):
        tab = table or load_table()
        look = "satellite"
        for name, g in tab["looks"].items():
            if episode_type in (g.get("episode_types") or []):
                look = name
                break
        return cls(tab, look=look, tokens=tokens)

    def _country_names(self) -> set[str]:
        if not hasattr(self, "_countries_cache"):
            names = set()
            shp = HERE.parent.parent.parent / "flipcut" / "timelapse" / "data" / "ne_admin0" / "ne_10m_admin_0_countries.shp"
            try:
                import shapefile
                for rec in shapefile.Reader(str(shp)).records():
                    d = rec.as_dict()
                    for key in ("NAME", "ADMIN", "SOVEREIGNT"):
                        if d.get(key):
                            names.add(str(d[key]).lower())
            except Exception:
                names = set()
            self._countries_cache = names
        return self._countries_cache

    # ---- classification
    def label_kind(self, text: str, declared: str | None = None) -> str:
        if declared:
            return declared
        low = str(text).strip().lower()
        if low in self.countries or low.replace("-", " ") in self.countries:
            return "country"
        if any(k in low for k in (self.classifier.get("water_keywords") or [])):
            return "water_body"
        if any(k in low for k in (self.classifier.get("event_keywords") or [])):
            return "event_title"
        return "place"

    def number_kind(self, text: str, sub: str | None = None, declared: str | None = None) -> str:
        if declared:
            return declared
        s = str(text).strip()
        for kind in ("percent", "quantity", "year", "date", "count"):
            rx = (self.classifier.get(kind) or {}).get("regex")
            if rx and re.match(rx, s, flags=re.IGNORECASE):
                return kind
        if sub and re.search(r"\d", sub):
            return "quantity"
        return "count"

    # ---- style
    def style(self, kind: str) -> dict:
        k = self.group["kinds"].get(kind) or self.group["kinds"].get("place") or {}
        return k

    def font(self, kind: str, px: float | None = None):
        st = self.style(kind)
        choice = st.get("font_choice") or "inter"
        target_px = float(px if px is not None else (st.get("px") or {}).get("p50") or 40)
        size = max(10, int(round(target_px / CAP_RATIO.get(choice, 0.72))))
        key = (choice, size)
        if key not in self._fonts:
            # Only Anton and Inter ship in fonts/; a learned choice that is not vendored falls
            # back to Inter instead of the 10 px PIL default (date / year labels rendered as an
            # almost invisible 10 px line when the family name had no file).
            fam = {"inter": "inter", "anton": "anton", "dejavu_serif_bold": "inter"}.get(choice, "inter")
            if GE.font_path(fam) is None:
                fam = "inter"
            self._fonts[key] = GE.load_font(fam, size)
        return self._fonts[key]

    def case(self, kind: str, text: str) -> str:
        c = (self.style(kind) or {}).get("case") or "title"
        if c in ("title", "title_case"):
            return _title(text)
        if c in ("upper", "allcaps"):
            return str(text).upper()
        if c in ("lower",):
            return str(text).lower()
        return str(text)

    def block_height(self, kind: str, sub: str | None = None) -> float:
        st = self.style(kind) or {}
        px = float((st.get("px") or {}).get("p50") or 40)
        h = px * 0.92
        if sub:
            h += 6.0 + px * 0.82 * 0.92
        return h

    def ink_size(self, kind: str, text: str, sub: str | None = None,
                 px: float | None = None, tilt_deg: float = 0.0) -> tuple[float, float]:
        """The box `draw` will actually paint for this string (main line + unit line).

        The label layout reserves this height: text_size() measures the font bbox, which is
        shorter than the drawn block, and a box a few pixels short put the number's top edge
        above the safe band (G-NUM-ZONE). A tilted string paints a rotated box, which is what
        the drawn ink box measures (NOV 2023 at 3.6 deg is 61 px tall, not 44).
        """
        st = self.style(kind) or {}
        f_main = self.font(kind, px)
        bw, bh, _ = _text_size(f_main, self.case(kind, text))
        sw, sh = 0, 0
        if sub:
            f_sub = self.font(kind, (st.get("px") or {}).get("p50", 40) * 0.82)
            sw, sh, _ = _text_size(f_sub, self.case(kind, sub))
        gap = 6 if sub else 0
        w_px, h_px = float(max(bw, sw)), float(bh + gap + sh)
        if abs(float(tilt_deg)) > 0.05:
            a = math.radians(abs(float(tilt_deg)))
            w_px, h_px = (w_px * math.cos(a) + h_px * math.sin(a),
                          h_px * math.cos(a) + w_px * math.sin(a))
        return (w_px, h_px)

    def dwell(self, kind: str, default: float = 2.0, pct: int = 50) -> float:
        """Learned on-screen dwell for a text kind.

        ``pct=90`` is used for an asset tag that follows a moving object (the ident tag): the
        reference keeps a name on the hull long enough to read after the hull settles, which
        is the long end of its own measured distribution — not a new constant.
        """
        st = self.style(kind) or {}
        d = (st.get("dwell_s") or {}).get(f"p{pct}") or (st.get("dwell_s") or {}).get("p50")
        cap = float((self.t.get("placement_rules") or {}).get("dwell_cap_s") or 4.0)
        if pct >= 90:
            cap = float((self.t.get("placement_rules") or {}).get("dwell_cap_p90_s") or cap * 1.6)
        return float(min(cap, d if d else default))

    def tilt(self, kind: str, axis_deg: float | None = None) -> float:
        st = self.style(kind) or {}
        base = float((st.get("tilt_deg") or {}).get("p50") or 0.0)
        if (st.get("tilt_deg") or {}).get("source") and axis_deg is not None:
            return float(axis_deg)
        return base

    # ---- drawing
    def draw(self, ov: Image.Image, xy: tuple[float, float], text: str, kind: str,
             sub: str | None = None, tilt_deg: float = 0.0, alpha: float = 1.0,
             font=None, px: float | None = None) -> tuple[int, int, int, int]:
        st = self.style(kind) or {}
        fill = _hex(st.get("fill_hex") or "#FFFFFF")
        if kind == "water_body":
            fill = _hex((self.t.get("contrast_safe") or {}).get("water_body_hex") or st.get("fill_hex"))
        unit_fill = _hex(st.get("unit_fill_hex") or "#FFFFFF") if sub else fill
        outline = st.get("outline") or {}
        stroke_px = int(round(float(outline.get("width_px") or 0.0)))
        stroke_col = _hex(outline.get("hex") or "#00000000")
        shadow = st.get("shadow") or {}
        shadow_off = (int(shadow.get("dx", 2)), int(shadow.get("dy", 3)))
        shadow_r = float(shadow.get("blur", 4))
        shadow_a = int(255 * float(shadow.get("alpha", 0.35)))
        f_main = font or self.font(kind, px)
        text_main = self.case(kind, text)
        text_sub = self.case(kind, sub) if sub else None
        if text_sub and (st.get("case") or "").startswith("value_unit"):
            text_sub = str(sub).lower()

        # layer large enough for tilt
        bw, bh, _ = _text_size(f_main, text_main)
        sw, sh = (0, 0)
        if text_sub:
            f_sub = self.font(kind, (st.get("px") or {}).get("p50", 40) * 0.82)
            sw, sh, _ = _text_size(f_sub, text_sub)
        gap = 6 if text_sub else 0
        total_w = max(bw, sw) + 2 * (stroke_px + abs(shadow_off[0]) + 8)
        total_h = bh + gap + sh + 2 * (stroke_px + abs(shadow_off[1]) + 8)
        layer = Image.new("RGBA", (int(total_w), int(total_h)), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        cx = total_w / 2.0
        y_main = (total_h - (bh + gap + sh)) / 2.0 + bh / 2.0
        y_sub = y_main + bh / 2.0 + gap + sh / 2.0
        # shadow + text via the shared stroked-text helper (same light direction everywhere)
        import render_event_test as R
        R.draw_stroked_text(layer, (cx, y_main), text_main, f_main, fill=fill,
                            stroke_px=stroke_px, stroke_fill=stroke_col,
                            shadow_r=shadow_r, shadow_off=shadow_off, anchor="mm",
                            shadow_alpha=shadow_a)
        if text_sub:
            f_sub = self.font(kind, (st.get("px") or {}).get("p50", 40) * 0.82)
            R.draw_stroked_text(layer, (cx, y_sub), text_sub, f_sub, fill=unit_fill,
                                stroke_px=stroke_px, stroke_fill=stroke_col,
                                shadow_r=shadow_r, shadow_off=shadow_off, anchor="mm",
                                shadow_alpha=shadow_a)
        if abs(tilt_deg) > 0.05:
            layer = layer.rotate(-float(tilt_deg), resample=Image.Resampling.BICUBIC, expand=True)
        if alpha < 0.999:
            a = layer.getchannel("A").point(lambda v, k=alpha: int(v * k))
            layer.putalpha(a)
        px0 = int(round(xy[0] - layer.width / 2.0))
        py0 = int(round(xy[1] - layer.height / 2.0))
        ov.alpha_composite(layer, (px0, py0))
        # Layout/collision uses the ink box (what the reader sees), not the padded layer
        # that carries the shadow and stroke margin.
        ink_w, ink_h = max(bw, sw), bh + gap + sh
        if abs(tilt_deg) > 0.05:
            a = math.radians(abs(float(tilt_deg)))
            ink_w, ink_h = ink_w * math.cos(a) + ink_h * math.sin(a), ink_h * math.cos(a) + ink_w * math.sin(a)
        box = (int(round(xy[0] - ink_w / 2.0)), int(round(xy[1] - ink_h / 2.0)),
               int(round(xy[0] + ink_w / 2.0)), int(round(xy[1] + ink_h / 2.0)))
        self.records.append({"kind": kind, "text": text_main, "sub": text_sub,
                             "bbox": box, "fill": list(fill[:3]), "stroke_px": stroke_px,
                             "tilt": round(float(tilt_deg), 2), "px": px or (st.get("px") or {}).get("p50")})
        return box

    # ---- need / placement helpers used by the renderer and QC
    def need_reason(self, kind: str, text: str, sub: str | None, narration: str) -> str:
        rules = self.t.get("need_rules") or {}
        if kind == "percent" and not rules.get("percent_default_on", False):
            return "core"  # caller may override from the spec; the gate records the reason
        if kind in ("year", "date"):
            return "era_anchor"
        num = re.sub(r"[^0-9.]", "", str(text))
        spoken = re.sub(r"[^0-9.]", "", str(narration or ""))
        if num and num in spoken:
            return "spoken_duplicate_hook"
        if kind in ("count", "percent"):
            return "beat_core"
        return "precision_value"

    def placement(self, kind: str) -> dict:
        return (self.t.get("placement_rules") or {}).get(kind) or {}

    def gate_summary(self) -> list[dict]:
        out = []
        for rec in self.records:
            st = self.style(rec["kind"]) or {}
            h_pct = round(100.0 * (rec["bbox"][3] - rec["bbox"][1]) / H, 2)
            out.append({**rec, "height_pct_h": h_pct,
                        "expected_px": (st.get("px") or {}).get("p50"),
                        "family": st.get("fill_family")})
        return out


def _text_size(font, text: str) -> tuple[float, float, tuple]:
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    bb = d.textbbox((0, 0), text, font=font)
    return float(bb[2] - bb[0]), float(bb[3] - bb[1]), bb
