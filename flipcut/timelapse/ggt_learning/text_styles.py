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
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import ggt_env as GE

W, H = 1080, 1920
HERE = Path(__file__).resolve().parent
TABLE_PATH = HERE / "learned_text_styles.json"
CAP_RATIO = {"inter": 0.72, "anton": 0.72, "dejavu_serif_bold": 0.70, "sans": 0.72}
FAMILY_FILE = {"inter": "inter", "anton": "anton", "dejavu_serif_bold": "inter"}

# Variable-font weight from the learned stroke ratio.
# `learned_text_styles.looks.*.kinds.*.stem_h` is the measured stroke thickness / glyph height
# of the reference typography (0.11-0.13 for every kind). The renderer used to load Inter with
# no weight at all (wght 400), so every non-caption string came out as the same thin stroke
# whatever the table said (request §7.1-a). Instead of a fixed 800, the axis value is found by
# rendering the same glyph at candidate weights and measuring it the way the table was measured
# (distance-transform ridge on the stroke -> thickness / glyph height). No invented constant:
# the target is the table's own number.
STEM_PROBE = "PLACE"
STEM_PROBE_PX = 320
WEIGHT_PROBE_STEPS = tuple(range(200, 901, 50))


def _stroke_ratio(mask: np.ndarray) -> float | None:
    """Stroke thickness / glyph height from a binary glyph mask (the table's stem_h definition).

    Same procedure as the reference measurement (``stroke_style.py``): distance-transform ridge
    of the ink, stroke = 2 x median ridge distance, divided by the glyph height. Measured at a
    large probe size so the ratio is a property of the font's weight, not of pixel quantisation
    at a 40 px label.
    """
    import cv2

    ys, xs = np.nonzero(mask)
    if len(ys) < 200:
        return None
    h = float(ys.max() - ys.min() + 1)
    dt = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
    ridge = (dt >= cv2.dilate(dt, np.ones((3, 3), np.uint8)) - 1e-6) & (dt >= 1.0)
    if ridge.sum() < 5:
        return None
    return 2.0 * float(np.median(dt[ridge])) / max(1.0, h)


@lru_cache(maxsize=64)
def stem_ratio(family: str, weight: int) -> float | None:
    """Measured stroke/height of one sample string at one weight (cached)."""
    try:
        f = GE.load_font(family, STEM_PROBE_PX, weight=float(weight))
    except Exception:
        return None
    img = Image.new("RGB", (STEM_PROBE_PX * 8, STEM_PROBE_PX * 2), (52, 78, 92))
    ImageDraw.Draw(img).text((STEM_PROBE_PX // 4, STEM_PROBE_PX // 4), STEM_PROBE,
                             font=f, fill=(248, 251, 248))
    arr = np.asarray(img).astype(np.int16)
    mx = arr.max(2)
    mn = arr.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1) * 255.0, 0.0)
    # Reference mask for white type (stroke_style.py: s <= 28 and v >= 232)
    return _stroke_ratio((sat <= 28.0) & (mx >= 232))


@lru_cache(maxsize=8)
def weight_curve(family: str) -> dict[int, float]:
    """Measured stroke ratio at every probe weight for one family (one pass per process)."""
    out = {}
    for w in WEIGHT_PROBE_STEPS:
        r = stem_ratio(family, w)
        if r:
            out[int(w)] = float(r)
    return out


@lru_cache(maxsize=32)
def weight_for_stem(family: str, target: float) -> int | None:
    """Variable-font weight whose measured stroke ratio is nearest ``target``.

    Returns None when the family does not vary with weight (a static face), so the caller keeps
    the default instead of pretending a weight was applied.
    """
    ratios = weight_curve(family)
    if len(ratios) < 2 or (max(ratios.values()) - min(ratios.values())) < 1e-3:
        return None
    best = min(ratios, key=lambda w: abs(ratios[w] - float(target)))
    # Refine around the coarse pick: the axis is continuous, and a 50-unit step is coarse enough
    # that a kind could land 10 % off its learned ratio (which the cross-kind check would read as
    # a real difference between kinds).
    for w in range(max(100, best - 60), min(901, best + 61), 5):
        r = stem_ratio(family, w)
        if r:
            ratios[int(w)] = float(r)
    return int(min(ratios, key=lambda w: abs(ratios[w] - float(target))))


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
        """The style this look paints ``kind`` with.

        A kind flagged ``historical_look_only`` was measured on the historical look (dark olive
        fill, no ring). In a modern look that fill is unreadable on the base plate: event_title
        measured 2.6:1 on all 7 samples and 'NOV 2023' 1.14-1.3:1 (request §7.1-a). The flag was
        written by the table builder and nothing read it. Now a modern look paints the kind with
        the fill / outline / shadow of its *own* most-measured bright kind (in the satellite look
        that is ``place``: 63 samples, white with a 1.2 px ring), keeping the kind's size, case,
        weight, tilt and dwell. Nothing is keyed on the kind's name, so a new kind inherits the
        same rule.
        """
        k = self.group["kinds"].get(kind) or self.group["kinds"].get("place") or {}
        if not k.get("historical_look_only") or self.look == "historical":
            return k
        cache = self.__dict__.setdefault("_modern_alias", {})
        if kind in cache:
            return cache[kind]
        ref = self._bright_reference()
        out = dict(k)
        for key in ("fill_hex", "fill_family", "unit_fill_hex", "outline", "shadow"):
            if key in ref:
                out[key] = ref[key]
        out.pop("historical_look_only", None)
        out["look_alias"] = self.look
        cache[kind] = out
        return out

    def _bright_reference(self) -> dict:
        """The look's own most-measured readable map kind (largest measured n).

        Kinds that are restricted to special scenes (``special_scenes_only``: a 16 px micro
        notation that only appears in a size infographic) and kinds that belong to the other
        look are not the general rule for this look, so they cannot be the replacement either.
        Nothing here keys on a kind's name.
        """
        best = None
        for name, st in (self.group.get("kinds") or {}).items():
            if not isinstance(st, dict) or st.get("historical_look_only") or st.get("special_scenes_only"):
                continue
            n = int(st.get("n") or 0)
            if best is None or n > best[0]:
                best = (n, st)
        return best[1] if best else {}

    def font(self, kind: str, px: float | None = None):
        st = self.style(kind)
        choice = st.get("font_choice") or "inter"
        target_px = float(px if px is not None else (st.get("px") or {}).get("p50") or 40)
        size = max(10, int(round(target_px / CAP_RATIO.get(choice, 0.72))))
        fam = FAMILY_FILE.get(choice, "inter")
        if GE.font_path(fam) is None:
            fam = "inter"
        stem = st.get("stem_h")
        weight = weight_for_stem(fam, float(stem)) if stem else None
        self.__dict__.setdefault("_weight_cache", {})[kind] = weight
        key = (fam, size, weight)
        if key not in self._fonts:
            # Only Anton and Inter ship in fonts/; a learned choice that is not vendored falls
            # back to Inter instead of the 10 px PIL default (date / year labels rendered as an
            # almost invisible 10 px line when the family name had no file).
            self._fonts[key] = GE.load_font(fam, size, weight=(float(weight) if weight else None))
        return self._fonts[key]

    def _fill_for_background(self, kind: str, fill: tuple, bg_luma: float) -> tuple:
        """A fill that clears the plate under the word (§7.2-3, general rule).

        The learned fill is used when it measures ``contrast_safe.min_ratio`` on this frame's
        background; otherwise the look's own bright fill is used. No kind is named and no
        colour is invented: both come from the table, and the threshold is the family's
        measured safe contrast.
        """
        import text_metrics as TM

        safe = self.t.get("contrast_safe") or {}
        min_ratio = float(safe.get("min_ratio") or 3.0)
        lf = float(TM._lum(np.array([[fill[0], fill[1], fill[2]]], dtype=np.float32))[0])
        if TM.wcag(lf, bg_luma) >= min_ratio:
            return fill
        ref = self._bright_reference()
        alt = _hex(ref.get("fill_hex") or "#FFFFFF")
        la = float(TM._lum(np.array([[alt[0], alt[1], alt[2]]], dtype=np.float32))[0])
        return alt if TM.wcag(la, bg_luma) > TM.wcag(lf, bg_luma) else fill

    def case(self, kind: str, text: str) -> str:
        # A spec can pin the letter case (`labels: {case: upper}`) where the reference look is
        # all-caps on the map (GGT writes SPAIN / GIBRALTAR). The table stays the default.
        forced = str(((self.tokens or {}).get("label_case") or "")).strip().lower()
        c = forced or (self.style(kind) or {}).get("case") or "title"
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

        Measured by painting the block once on a scratch layer and taking the visible-pixel
        box, instead of re-deriving it from font metrics: a tilted two-line block whose lines
        have different widths does not cover its rotated rectangle, so the analytic box was
        up to 30 px taller than the glyphs (G-LBL-INK-MATCH). The result is cached per string.
        """
        key = (str(kind), str(text), str(sub), round(float(tilt_deg), 2),
               (float(px) if px is not None else None))
        cache = self.__dict__.setdefault("_paint_cache", {})
        if key in cache:
            return cache[key]
        canvas = Image.new("RGBA", (1600, 600), (0, 0, 0, 0))
        self.draw(canvas, (800.0, 300.0), text, kind, sub=sub, tilt_deg=float(tilt_deg),
                  alpha=1.0, font=self.font(kind, px), px=px)
        rec = self.records.pop()
        p = rec.get("paint") or rec.get("bbox")
        size = (float(p[2] - p[0]), float(p[3] - p[1]))
        cache[key] = size
        return size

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
             font=None, px: float | None = None, bg_luma: float | None = None,
             fill_lock: tuple | None = None,
             scrim_luma: float | None = None,
             scrim_state: bool | None = None,
             plate: bool = False) -> tuple[int, int, int, int]:
        st = self.style(kind) or {}
        fill = _hex(st.get("fill_hex") or "#FFFFFF")
        if kind == "water_body":
            fill = _hex((self.t.get("contrast_safe") or {}).get("water_body_hex") or st.get("fill_hex"))
        if bg_luma is not None:
            fill = self._fill_for_background(kind, fill, float(bg_luma))
        # A label keeps the fill it appeared with for its whole visible run: the contrast rule
        # picks a different colour as the camera carries the word over brighter ground, and a
        # word that turns from teal to white mid-hold is a style jump the motion strip reads as
        # a 56 % scale pop (red_sea SUEZ CANAL t=15.2 -> 15.6). The run's own start frame
        # decides once; `episode_render` locks the background luma it decided on.
        if fill_lock is not None and len(fill_lock) >= 3:
            fill = (int(fill_lock[0]), int(fill_lock[1]), int(fill_lock[2]), fill[3])
        unit_fill = _hex(st.get("unit_fill_hex") or "#FFFFFF") if sub else fill
        if sub and bg_luma is not None and unit_fill == fill:
            unit_fill = fill
        outline = st.get("outline") or {}
        stroke_px = int(round(float(outline.get("width_px") or 0.0)))
        stroke_col = _hex(outline.get("hex") or "#00000000")
        # Spec-pinned halo (`labels: {halo_px: 3}`): the reference separates a map name from a
        # bright plate with a dark contour, and a 1 px learned outline drops to WCAG 1.9 on a
        # sunlit desert. The learned table stays the default; a spec that renders over 2.5D
        # relief asks for the heavier halo.
        halo = int(float((self.tokens or {}).get("label_halo_px") or 0))
        if halo and kind != "number":
            stroke_px = max(stroke_px, halo)
            stroke_col = (10, 12, 14, 235)
        shadow = st.get("shadow") or {}
        shadow_off = (int(shadow.get("dx", 2)), int(shadow.get("dy", 3)))
        shadow_r = float(shadow.get("blur", 4))
        shadow_a = int(255 * float(shadow.get("alpha", 0.35)))
        f_main = font or self.font(kind, px)
        text_main = self.case(kind, text)
        # The unit / explainer line is NOT an all-caps line: the learned case is the *main*
        # number's case, and applying it to the sub line produced ALL-CAPS explainers
        # ('SHIPS IN 2023'), which the reference never writes and G-NUM-NEED forbids. The spec's
        # own wording is kept; only the table's value_unit case lowercases it.
        text_sub = (str(sub) if sub else None)
        if text_sub and (st.get("case") or "").startswith("value_unit"):
            text_sub = str(sub).lower()

        # layer large enough for tilt
        bw, bh, bb_main = _text_size(f_main, text_main)
        sw, sh = (0, 0)
        bb_sub = None
        if text_sub:
            f_sub = self.font(kind, (st.get("px") or {}).get("p50", 40) * 0.82)
            sw, sh, bb_sub = _text_size(f_sub, text_sub)
        gap = 6 if text_sub else 0
        # "mm" centres the em box, while the ink box of a caps line sits above that centre.
        # The trace ink (and every collision test built on it) is the *glyph* box, so the
        # glyph is shifted by the difference: otherwise the box the layout dodged and the
        # pixels the viewer sees are two different rectangles (26-35 px apart on a moving
        # BAB label, request §8.2).
        dy_main = _ink_center_offset(bb_main, f_main)
        dy_sub = _ink_center_offset(bb_sub, f_sub) if bb_sub is not None else 0.0
        total_w = max(bw, sw) + 2 * (stroke_px + abs(shadow_off[0]) + 8)
        total_h = bh + gap + sh + 2 * (stroke_px + abs(shadow_off[1]) + 8)
        layer = Image.new("RGBA", (int(total_w), int(total_h)), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        cx = total_w / 2.0
        top = (total_h - (bh + gap + sh)) / 2.0
        y_main = top + bh / 2.0 - dy_main
        y_sub = top + bh + gap + sh / 2.0 - dy_sub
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
        # The box the pixels actually cover, measured before the layer is rotated/pasted
        # (alpha >= 0.5 keeps the glyph + its ring; the 0.30-alpha shadow is not ink).
        painted = _alpha_box(layer, 0.5)
        if abs(tilt_deg) > 0.05:
            layer = layer.rotate(-float(tilt_deg), resample=Image.Resampling.BICUBIC, expand=True)
            painted = _alpha_box(layer, 0.5)
        if alpha < 0.999:
            a = layer.getchannel("A").point(lambda v, k=alpha: int(v * k))
            layer.putalpha(a)
        # Paste so the *painted* glyph box is centred on xy. The em-box anchor and the glyph
        # box are two different rectangles (a two-line block sits 13 px off), and every
        # collision test, clamp and pixel gate talks about the glyph box.
        if painted:
            px0 = int(round(xy[0] - (painted[0] + painted[2]) / 2.0))
            py0 = int(round(xy[1] - (painted[1] + painted[3]) / 2.0))
        else:
            px0 = int(round(xy[0] - layer.width / 2.0))
            py0 = int(round(xy[1] - layer.height / 2.0))
        # Contrast plate. The fill cannot be brighter than white, so when the ground under the
        # words is too bright for the learned minimum (measured 2.2:1 for white on the sunlit
        # hatch) the ground is darkened instead of the letters: a soft dark plate that reaches
        # past the glyph box, because the contrast gate reads the ring 14 px outside it.
        ground = scrim_luma if scrim_luma is not None else bg_luma
        scrim_on = False
        if painted and ground is not None:
            import text_metrics as _TM
            lf = float(_TM._lum(np.array([[fill[0], fill[1], fill[2]]], dtype=np.float32))[0])
            safe_min = float((self.t.get("contrast_safe") or {}).get("min_ratio") or 3.0)
            ratio = _TM.wcag(lf, float(ground))
            # Hysteresis: the plate switches on the moment the ground is too bright, and off
            # only once the ground is clearly darker again - a plate appearing and vanishing
            # around the threshold would be its own mid-run flash.
            # The gate reads the *composited* frame, and a label that sits just on the floor
            # (measured p10 2.95 against a 3.0 minimum) needs the plate before it is under it,
            # not after: arm at 1.15x the minimum, hold while already armed.
            scrim_on = (ratio < safe_min * 1.40) if scrim_state is True else (ratio < safe_min * 1.15)
            if scrim_on:
                self._draw_contrast_plate(ov, (px0 + painted[0], py0 + painted[1],
                                              px0 + painted[2], py0 + painted[3]))
        if plate and painted:
            # The comparison pair rides on a deliberate panel, not on the soft rescue plate: a
            # deep surface, a 1 px hairline and a shadow that lifts it a millimetre off the map.
            # The old blurred lozenge (pad 16, alpha 0.38, blur 3) read as a grey box drawn by
            # hand; a crisp edge is what makes the two figures read as one designed object.
            self._draw_editorial_panel(ov, (px0 + painted[0], py0 + painted[1],
                                           px0 + painted[2], py0 + painted[3]))
        ov.alpha_composite(layer, (px0, py0))
        # Layout/collision uses the ink box (what the reader sees), not the padded layer
        # that carries the shadow and stroke margin.
        ink_w, ink_h = max(bw, sw), bh + gap + sh
        if abs(tilt_deg) > 0.05:
            a = math.radians(abs(float(tilt_deg)))
            ink_w, ink_h = ink_w * math.cos(a) + ink_h * math.sin(a), ink_h * math.cos(a) + ink_w * math.sin(a)
        box = (int(round(xy[0] - ink_w / 2.0)), int(round(xy[1] - ink_h / 2.0)),
               int(round(xy[0] + ink_w / 2.0)), int(round(xy[1] + ink_h / 2.0)))
        paint = ((painted[0] + px0, painted[1] + py0, painted[2] + px0, painted[3] + py0)
                 if painted else box)
        self.records.append({"kind": kind, "text": text_main, "sub": text_sub,
                             "scrim": bool(scrim_on), "plate": bool(plate),
                             "bbox": box, "paint": list(paint), "fill": list(fill[:3]),
                             "stroke_px": stroke_px,
                             "weight": self.__dict__.get("_weight_cache", {}).get(kind),
                             "family": FAMILY_FILE.get(st.get("font_choice") or "inter", "inter"),
                             "tilt": round(float(tilt_deg), 2), "px": px or (st.get("px") or {}).get("p50")})
        return box

    @staticmethod
    def _draw_editorial_panel(ov: Image.Image, box: tuple[int, int, int, int],
                              pad_x: int = 34, pad_y: int = 40, alpha: float = 1.0) -> None:
        """A designed panel for an editorial figure pair: deep surface, 1 px hairline, soft shadow.

        Deliberately *not* blurred at the edge: the reference look this follows (Linear /
        Anthropic product surfaces) is a precise edge on a deep neutral, with the accent carried
        by one value and nothing else. The shadow is the only soft part, and it sits outside the
        border so the panel keeps its measured rectangle for the contrast gate.
        """
        # The block box is the *unpainted* ink box; the drawn glyphs carry a stroke and a
        # descender below it, so the panel takes a little more room at the bottom than the top.
        x0, y0 = max(0, int(box[0]) - pad_x), max(0, int(box[1]) - pad_y + 8)
        x1, y1 = min(W, int(box[2]) + pad_x), min(H, int(box[3]) + pad_y + 10)
        if x1 - x0 < 8 or y1 - y0 < 8 or alpha <= 0.01:
            return
        alpha = max(0.0, min(1.0, float(alpha)))
        radius = int(max(10, min(22, (y1 - y0) * 0.16)))
        shadow = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        sm = Image.new("L", ov.size, 0)
        ImageDraw.Draw(sm).rounded_rectangle((x0, y0 + 4, x1, y1 + 8), radius=radius, fill=150)
        sm = sm.point(lambda v: int(v * alpha))
        shadow.putalpha(sm.filter(ImageFilter.GaussianBlur(16.0)))
        ov.alpha_composite(shadow)
        panel = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        pd = ImageDraw.Draw(panel)
        pd.rounded_rectangle((x0, y0, x1, y1), radius=radius,
                             fill=(11, 14, 19, int(round(238 * alpha))))
        pd.rounded_rectangle((x0, y0, x1, y1), radius=radius,
                             outline=(255, 255, 255, int(round(72 * alpha))), width=1)
        # a 1 px top highlight is what separates a deep surface from a flat grey box
        pd.line((x0 + radius, y0 + 1, x1 - radius, y0 + 1),
                fill=(255, 255, 255, int(round(26 * alpha))), width=1)
        ov.alpha_composite(panel)

    @staticmethod
    def _draw_contrast_plate(ov: Image.Image, box: tuple[int, int, int, int],
                             pad: int = 22, alpha: float = 0.26, blur: float = 8.0) -> None:
        """A soft dark plate behind a label block (contrast plate, not a UI box).

        ``pad`` reaches past the 14 px ring the measured contrast gate reads around the glyph
        box, and the blur keeps the edge from reading as a rectangle on the map. The plate is
        a *floor*, not a panel: on the sunlit Egypt hatch (red_sea b11) the old 0.34 alpha read
        as a grey lozenge sitting on the map while the measured p10 of the values was 4.31:1
        (minimum 3.0). 0.26 keeps the same footprint and still lands ~3.5:1 there.
        """
        x0, y0 = max(0, int(box[0]) - pad), max(0, int(box[1]) - pad)
        x1, y1 = min(W, int(box[2]) + pad), min(H, int(box[3]) + pad)
        if x1 - x0 < 4 or y1 - y0 < 4:
            return
        mask = Image.new("L", ov.size, 0)
        r = int(max(6, min(26, (y1 - y0) / 2.0)))
        ImageDraw.Draw(mask).rounded_rectangle((x0, y0, x1, y1), radius=r, fill=255)
        if blur > 0:
            mask = mask.filter(ImageFilter.GaussianBlur(float(blur)))
        mask = mask.point(lambda v: int(v * float(alpha)))
        plate = Image.new("RGBA", ov.size, (8, 11, 15, 255))
        plate.putalpha(mask)
        ov.alpha_composite(plate)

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


def _ink_center_offset(bb, font) -> float:
    """How far a glyph's ink centre sits from the em-box centre an ``mm`` anchor uses."""
    try:
        ascent, descent = font.getmetrics()
        em_center = (float(ascent) + float(descent)) / 2.0
    except Exception:
        em_center = float(getattr(font, "size", 0)) / 2.0
    return ((float(bb[1]) + float(bb[3])) / 2.0) - em_center


def _alpha_box(layer: Image.Image, thr: float = 0.5) -> tuple[int, int, int, int] | None:
    """Bounding box of the layer's visible pixels (alpha >= thr), or None if empty."""
    a = np.asarray(layer.getchannel("A"))
    ys, xs = np.nonzero(a >= int(round(255 * float(thr))))
    if len(xs) == 0:
        return None
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def _text_size(font, text: str) -> tuple[float, float, tuple]:
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    bb = d.textbbox((0, 0), text, font=font)
    return float(bb[2] - bb[0]), float(bb[3] - bb[1]), bb
