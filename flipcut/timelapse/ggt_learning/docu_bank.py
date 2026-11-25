"""Load FlipCut documentary sprites from ``../assets_docu/manifest.json``.

Bank convention (see assets_docu/README.md):
  * 512×512 RGBA, pedestal-free (base=0), alpha halo 0.0
  * ``foot`` = last mass row of ink (waterline for ships); default ``anchor`` = (256, 488)
  * Place a sprite by putting ``foot`` on the map point — never by canvas centre or top-left
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
DEFAULT_BANK = HERE.parent / "assets_docu"


@dataclass(frozen=True)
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

    def load(self) -> Image.Image:
        return Image.open(self.file).convert("RGBA")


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
            self.assets[a["id"]] = DocuAsset(
                id=a["id"],
                era=a.get("era", ""),
                category=a.get("category", ""),
                ko=a.get("ko", ""),
                file=self.bank_dir / Path(a["file"]).name,
                canvas=tuple(a.get("canvas") or (512, 512)),
                bbox=tuple(a.get("bbox") or (0, 0, 512, 512)),
                size=tuple(a.get("size") or (512, 512)),
                anchor=tuple(a.get("anchor") or (256, 488)),
                foot=tuple(a.get("foot") or a.get("anchor") or (256, 488)),
                figure_h=int(a.get("figure_h") or (a.get("size") or [512, 512])[1]),
                fit=int(a.get("fit") or 470),
                base=int(a.get("base") or 0),
                halo_ratio=float((a.get("qc") or {}).get("halo_ratio") or 0.0),
            )
        self._cache: dict[str, Image.Image] = {}

    def __contains__(self, aid: str) -> bool:
        return aid in self.assets

    def get(self, aid: str) -> DocuAsset:
        return self.assets[aid]

    def image(self, aid: str) -> Image.Image:
        if aid not in self._cache:
            self._cache[aid] = self.assets[aid].load()
        return self._cache[aid]

    def paste(
        self,
        ov: Image.Image,
        aid: str,
        x: float,
        y: float,
        canvas_px: float = 200.0,
        alpha: float = 1.0,
        lift_px: float = 0.0,
    ) -> tuple[int, int, int, int]:
        """Composite ``aid`` onto ``ov`` so its foot lands at screen (x, y).

        ``canvas_px`` is the on-screen size of the 512 canvas (longest-side scale).
        ``lift_px`` raises air units above the ground point (positive = up the screen).
        Returns the destination bbox (dx, dy, dx+w, dy+h).
        """
        asset = self.assets[aid]
        im = self.image(aid)
        cw, ch = asset.canvas
        scale = float(canvas_px) / float(cw)
        w = max(1, int(round(cw * scale)))
        h = max(1, int(round(ch * scale)))
        sp = im.resize((w, h), Image.Resampling.LANCZOS)
        al = max(0.0, min(1.0, float(alpha)))
        if al <= 0.0:
            return (0, 0, 0, 0)
        if al < 0.999:
            a = sp.getchannel("A").point(lambda v, k=al: int(v * k))
            sp.putalpha(a)
        fx, fy = asset.foot
        dx = int(round(x - fx * scale))
        dy = int(round(y - fy * scale - lift_px))
        ov.alpha_composite(sp, (dx, dy))
        return (dx, dy, dx + w, dy + h)
