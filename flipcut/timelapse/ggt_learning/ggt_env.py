"""Portable runtime config for ggt_learning (no hard-coded machine paths).

Environment variables (all optional):
  FLIPCUT_FFMPEG / FLIPCUT_FFPROBE   ffmpeg/ffprobe executables (fallback: PATH lookup)
  FLIPCUT_FONTS_DIR                  directory with Anton-Regular.ttf / Inter-Variable.ttf
                                     (fallback: vendored ./fonts, OFL-1.1; then system fonts; then PIL default)
  FLIPCUT_GGT_REF_DIR                local GGT reference MP4 dir (only needed to re-measure)
  FLIPCUT_OUT_DIR                    default output dir for renders/QC (fallback: ./ggt_learning_test_output)
  FLIPCUT_WORK_DIR                   scratch dir (fallback: system temp)
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENDORED_FONTS = HERE / "fonts"

FONT_FILES = {
    "anton": ["Anton-Regular.ttf"],
    "inter": ["Inter-Variable.ttf", "Inter-VariableFont_opsz,wght.ttf"],
    "sans_bold": ["DejaVuSans-Bold.ttf"],
    "sans": ["DejaVuSans.ttf"],
}
_SYSTEM_FONT_DIRS = [
    Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".fonts",
    Path.home() / ".local/share/fonts", Path("/Library/Fonts"), Path("C:/Windows/Fonts"),
]


def _exe(env_key: str, name: str) -> str:
    v = os.environ.get(env_key)
    if v:
        return v
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(f"{name} not found: install it or set {env_key}")
    return found


def ffmpeg() -> str:
    return _exe("FLIPCUT_FFMPEG", "ffmpeg")


def ffprobe() -> str:
    return _exe("FLIPCUT_FFPROBE", "ffprobe")


def font_path(family: str) -> str | None:
    names = FONT_FILES.get(family, [family])
    dirs = []
    if os.environ.get("FLIPCUT_FONTS_DIR"):
        dirs.append(Path(os.environ["FLIPCUT_FONTS_DIR"]))
    dirs.append(VENDORED_FONTS)
    for d in dirs:
        for n in names:
            if (d / n).is_file():
                return str(d / n)
    for d in _SYSTEM_FONT_DIRS:
        if d.is_dir():
            for n in names:
                hit = next(d.rglob(n), None)
                if hit:
                    return str(hit)
    return None


def load_font(family: str, size: int, weight: float | None = None):
    from PIL import ImageFont
    p = font_path(family) or font_path("sans_bold")
    if not p:
        return ImageFont.load_default()
    f = ImageFont.truetype(p, size)
    if weight is not None:
        try:
            f.set_variation_by_axes([14.0, float(weight)])
        except Exception:
            pass
    return f


def out_dir() -> Path:
    return Path(os.environ.get("FLIPCUT_OUT_DIR", Path.cwd() / "ggt_learning_test_output"))


def work_dir(name: str) -> Path:
    base = Path(os.environ.get("FLIPCUT_WORK_DIR", tempfile.gettempdir()))
    return base / name


def ref_dir() -> Path | None:
    v = os.environ.get("FLIPCUT_GGT_REF_DIR")
    return Path(v) if v else None
