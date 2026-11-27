"""Load FlipCut documentary sprites from ``../assets_docu/manifest.json``.

Bank convention (see assets_docu/README.md):
  * 512×512 RGBA, pedestal-free (base=0), alpha halo 0.0
  * ``foot`` = last mass row of ink (waterline for ships); default ``anchor`` = (256, 488)
  * Place a standing sprite by putting ``foot`` on the map point — never by canvas centre
    or top-left. FX sequences use ``pivot`` (usually canvas centre). Attack arrows use
    the shaft's left-centre / head base-centre pivots and must be tiled, not stretched.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
DEFAULT_BANK = HERE.parent / "assets_docu"

SHAFT_W_SRC = 80
ARROW_HEAD_X = 32
ARROW_TILE = 512


def _resolve(bank_dir: Path, rel: str) -> Path:
    p = Path(rel)
    parts = p.parts
    if parts and parts[0] == "assets_docu":
        return bank_dir.joinpath(*parts[1:])
    if p.is_absolute():
        return p
    return bank_dir / p


@dataclass
class DocuAsset:
    id: str
    era: str
    category: str
    ko: str
    file: Path
    canvas: tuple[int, int]
    bbox: tuple[int, int, int, int]
    size: tuple[int, int]
    anchor: tuple[float, float]
    foot: tuple[float, float]
    figure_h: int
    fit: int
    base: int
    halo_ratio: float
    pivot: tuple[float, float] | None = None
    pivot_mode: str = "foot"
    frames: list[Path] = field(default_factory=list)
    fps: float = 12.0
    duration_ms: int = 0
    raw: dict = field(default_factory=dict)

    def load(self) -> Image.Image:
        return Image.open(self.file).convert("RGBA")

    def placement(self) -> tuple[float, float]:
        """Pixel in the 512 canvas that should land on the map point."""
        mode = (self.pivot_mode or "foot").lower()
        if mode in ("center", "centre", "left-center", "base-center") and self.pivot:
            return self.pivot
        if self.pivot and mode not in ("foot", "", "anchor"):
            return self.pivot
        return self.foot


class DocuBank:
    def __init__(self, bank_dir: Path | None = None):
        self.bank_dir = Path(bank_dir) if bank_dir else DEFAULT_BANK
        man_path = self.bank_dir / "manifest.json"
        if not man_path.is_file():
            raise FileNotFoundError(
                f"Documentary asset bank not found at {man_path}. "
                "Sparse-checkout / clone must include flipcut/timelapse/assets_docu/."
            )
        man = json.loads(man_path.read_text(encoding="utf-8"))
        self.meta = {k: man[k] for k in man if k != "assets"}
        self.assets: dict[str, DocuAsset] = {}
        for a in man["assets"]:
            frames = [_resolve(self.bank_dir, r) for r in (a.get("frames") or [])]
            poster = _resolve(self.bank_dir, a["file"])
            if frames and not poster.exists():
                poster = frames[min(int(a.get("poster_index") or 0), len(frames) - 1)]
            pivot = tuple(a["pivot"]) if a.get("pivot") else None
            foot = tuple(a.get("foot") or a.get("anchor") or (256, 488))
            self.assets[a["id"]] = DocuAsset(
                id=a["id"],
                era=a.get("era", ""),
                category=a.get("category", ""),
                ko=a.get("ko", ""),
                file=poster,
                canvas=tuple(a.get("canvas") or (512, 512)),
                bbox=tuple(a.get("bbox") or (0, 0, 512, 512)),
                size=tuple(a.get("size") or (512, 512)),
                anchor=tuple(a.get("anchor") or (256, 488)),
                foot=foot,
                figure_h=int(a.get("figure_h") or (a.get("size") or [512, 512])[1]),
                fit=int(a.get("fit") or 470),
                base=int(a.get("base") or 0),
                halo_ratio=float((a.get("qc") or {}).get("halo_ratio") or (a.get("qc") or {}).get("halo_max") or 0.0),
                pivot=pivot,
                pivot_mode=str(a.get("pivot_mode") or ("center" if a.get("category") == "fx" else "foot")),
                frames=frames,
                fps=float(a.get("fps") or 12),
                duration_ms=int(a.get("duration_ms") or 0),
                raw=a,
            )
        self._cache: dict[str, Image.Image] = {}

    def __contains__(self, aid: str) -> bool:
        return aid in self.assets

    def get(self, aid: str) -> DocuAsset:
        return self.assets[aid]

    def image(self, aid: str, frame: int | None = None) -> Image.Image:
        asset = self.assets[aid]
        if frame is not None and asset.frames:
            idx = max(0, min(frame, len(asset.frames) - 1))
            key = f"{aid}#f{idx}"
            if key not in self._cache:
                self._cache[key] = Image.open(asset.frames[idx]).convert("RGBA")
            return self._cache[key]
        if aid not in self._cache:
            self._cache[aid] = asset.load()
        return self._cache[aid]

    def _composite(
        self,
        ov: Image.Image,
        im: Image.Image,
        x: float,
        y: float,
        canvas: tuple[int, int],
        pivot: tuple[float, float],
        canvas_px: float,
        alpha: float,
        lift_px: float = 0.0,
    ) -> tuple[int, int, int, int]:
        cw, ch = canvas
        scale = float(canvas_px) / float(cw)
        w = max(1, int(round(im.width * scale))) if im.size != (cw, ch) else max(1, int(round(cw * scale)))
        h = max(1, int(round(im.height * scale))) if im.size != (cw, ch) else max(1, int(round(ch * scale)))
        # When the image is the full 512 canvas, scale both sides from canvas.
        if im.size == (cw, ch):
            w = max(1, int(round(cw * scale)))
            h = max(1, int(round(ch * scale)))
        sp = im.resize((w, h), Image.Resampling.LANCZOS)
        al = max(0.0, min(1.0, float(alpha)))
        if al <= 0.0:
            return (0, 0, 0, 0)
        if al < 0.999:
            a = sp.getchannel("A").point(lambda v, k=al: int(v * k))
            sp.putalpha(a)
        sx = w / im.width
        sy = h / im.height
        dx = int(round(x - pivot[0] * sx))
        dy = int(round(y - pivot[1] * sy - lift_px))
        ov.alpha_composite(sp, (dx, dy))
        return (dx, dy, dx + w, dy + h)

    def paste(
        self,
        ov: Image.Image,
        aid: str,
        x: float,
        y: float,
        canvas_px: float = 200.0,
        alpha: float = 1.0,
        lift_px: float = 0.0,
        frame: int | None = None,
        use_pivot: bool | None = None,
    ) -> tuple[int, int, int, int]:
        """Composite ``aid`` onto ``ov`` so its placement point lands at (x, y).

        ``canvas_px`` is the on-screen size of the 512 canvas (longest-side scale).
        ``lift_px`` raises air units above the ground point (positive = up the screen).
        By default standing sprites (units, pins, flags, cutouts) use ``foot``;
        FX uses ``pivot``. Pass ``use_pivot=True/False`` to override.
        Returns the destination bbox (dx, dy, dx+w, dy+h).
        """
        asset = self.assets[aid]
        im = self.image(aid, frame=frame)
        if use_pivot is True:
            pivot = asset.pivot or (asset.canvas[0] / 2.0, asset.canvas[1] / 2.0)
        elif use_pivot is False:
            pivot = asset.foot
        else:
            pivot = asset.placement()
        return self._composite(ov, im, x, y, asset.canvas, pivot, canvas_px, alpha, lift_px)

    def paste_fx(
        self,
        ov: Image.Image,
        aid: str,
        x: float,
        y: float,
        t_s: float,
        canvas_px: float = 200.0,
        alpha: float = 1.0,
        hold_last: bool = False,
        fade_after: bool = True,
    ) -> tuple[int, int, int, int] | None:
        """Play a documentary FX sequence (centre-pivoted) at screen (x, y)."""
        asset = self.assets[aid]
        if not asset.frames or t_s < 0:
            return None
        fps = asset.fps or 12.0
        idx = int(t_s * fps)
        n = len(asset.frames)
        fade = 1.0
        if idx >= n:
            if not hold_last:
                return None
            idx = n - 1
            if fade_after:
                # 4-frame fade after the last cell
                extra = t_s - (n - 1) / fps
                fade = max(0.0, 1.0 - extra / (4.0 / fps))
                if fade <= 0.0:
                    return None
        return self.paste(
            ov, aid, x, y, canvas_px=canvas_px, alpha=alpha * fade,
            frame=idx, use_pivot=True,
        )

    def compose_arrow(self, color: str, shaft_src_px: int) -> Image.Image:
        """Tile the body and attach the head; result is a horizontal arrow on a
        512-tall canvas, tail at x=0, y=256."""
        key = "blue" if color.lower().startswith("b") else "red"
        tile = self.image(f"arrow_shaft_tile_{key}_docu")
        head = self.image(f"arrow_head_{key}_docu")
        head_len = _head_len(head, ARROW_HEAD_X)
        shaft = max(1, int(shaft_src_px))
        repeats = max(1, int(math.ceil(shaft / ARROW_TILE)))
        out_w = shaft + head_len
        out = Image.new("RGBA", (out_w, ARROW_TILE), (0, 0, 0, 0))
        for i in range(repeats):
            x = i * ARROW_TILE
            if x >= shaft:
                break
            src = tile if x + ARROW_TILE <= shaft else tile.crop((0, 0, shaft - x, ARROW_TILE))
            out.alpha_composite(src, (x, 0))
        out.alpha_composite(head.crop((ARROW_HEAD_X, 0, ARROW_HEAD_X + head_len, ARROW_TILE)), (shaft, 0))
        return out

    def paste_arrow(
        self,
        ov: Image.Image,
        color: str,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        shaft_px: float = 16.0,
        alpha: float = 1.0,
        shorten: float = 0.0,
        grow: float = 1.0,
    ) -> tuple[int, int, int, int] | None:
        """Draw a textured attack arrow from (x0, y0) to (x1, y1).

        ``shaft_px`` is the on-screen thickness of the 80px source shaft.
        ``shorten`` pulls the tip back from the target (px) so it does not cover the hit.
        ``grow`` in [0,1] draws the arrow along its path (Japan t=10 style) instead of
        popping on at full length.
        """
        dx, dy = float(x1) - float(x0), float(y1) - float(y0)
        dist = math.hypot(dx, dy)
        if dist < 12 or alpha <= 0:
            return None
        if shorten:
            dist = max(12.0, dist - shorten)
            x1 = x0 + dx * (dist / math.hypot(dx, dy))
            y1 = y0 + dy * (dist / math.hypot(dx, dy))
            dx, dy = x1 - x0, y1 - y0
        grow = max(0.0, min(1.0, float(grow)))
        if grow < 0.999:
            if grow < 0.04:
                return None
            dist = max(12.0, dist * grow)
            hyp = math.hypot(dx, dy) or 1.0
            x1 = x0 + dx * (dist / hyp)
            y1 = y0 + dy * (dist / hyp)
            dx, dy = x1 - x0, y1 - y0
        scale = float(shaft_px) / float(SHAFT_W_SRC)
        head = self.image(f"arrow_head_{'blue' if color.lower().startswith('b') else 'red'}_docu")
        head_len = _head_len(head, ARROW_HEAD_X)
        # On-screen length includes the head; source shaft is (dist/scale - head).
        shaft_src = max(32, int(round(dist / scale)) - head_len)
        arrow = self.compose_arrow(color, shaft_src)
        w = max(1, int(round(arrow.width * scale)))
        h = max(1, int(round(arrow.height * scale)))
        sp = arrow.resize((w, h), Image.Resampling.LANCZOS)
        al = max(0.0, min(1.0, float(alpha)))
        if al < 0.999:
            a = sp.getchannel("A").point(lambda v, k=al: int(v * k))
            sp.putalpha(a)
        # Screen angle: +x is 0, clockwise with y-down is atan2(dy, dx)
        ang_deg = -math.degrees(math.atan2(dy, dx))  # PIL rotate is CCW, y-up
        # Pivot in the unrotated scaled arrow: tail at (0, 256*scale)
        tail = (0.0, (ARROW_TILE / 2.0) * scale)
        rot = sp.rotate(ang_deg, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=(0, 0, 0, 0))
        # Where the tail landed in the expanded image
        tw, th = sp.size
        cx, cy = tw / 2.0, th / 2.0
        rad = math.radians(ang_deg)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        # Vector from centre to tail, rotated by PIL (CCW)
        vx, vy = tail[0] - cx, tail[1] - cy
        rx = vx * cos_a - vy * sin_a
        ry = vx * sin_a + vy * cos_a
        # Expanded image centre
        ecx, ecy = rot.width / 2.0, rot.height / 2.0
        tail_x, tail_y = ecx + rx, ecy + ry
        dx0 = int(round(x0 - tail_x))
        dy0 = int(round(y0 - tail_y))
        ov.alpha_composite(rot, (dx0, dy0))
        return (dx0, dy0, dx0 + rot.width, dy0 + rot.height)


def _head_len(head: Image.Image, hx: int) -> int:
    a = np.asarray(head)[..., 3]
    cols = np.where((a > 20).any(0))[0]
    return int(cols.max() - hx + 1) if cols.size else 0
