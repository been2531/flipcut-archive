"""The one place the v2 engine touches the archive's asset tree.

Before the integration the v2 compositor reached into the archive by absolute
path (`/workspace/flipcut-archive/ggt_template/assets/blasts/explosion03.png`)
and knew exactly one icon family, while the archive's own 27 extruded 3D icons,
the 3D-baked `models3d/props` set, the Kenney blast sequences and the four
basemap looks (`basemap_style.paint_*`) were unreachable from it.

Now there is a single mapping:

    v2 `prop`  icon: "tank"            → assets/models3d/props/tank*.png
                                        → assets/icons/extrude/tank.png
                                        → assets/icons/props/..., fluent_color/...
    v2 `prop`  icon: "model:tank"      → models3d only (3D bake, yaw variants)
    v2 `prop`  icon: "extrude:ship"    → icons/extrude only
    v2 `blast` look: "explosion"       → assets/blasts/explosion00..08 sequence
                     "smoke|fire|spark"
    v2 `plate` state: "blueprint"      → plate_look(), palette of
                                         `basemap_style.paint_blueprint`
                     "sepia" | "dark" | "satellite"

The four plate *looks* are re-implemented here over the v2 plate + its land mask
instead of calling `basemap_style.paint_*` directly, because those painters read
their own 4096-px world raster and `core.MERC_SIZE`, which the v2 plate path
pins to 8192 (ggt_v2's frame geometry). Measured in this checkout: with
MERC_SIZE=8192 `basemap_style.land_field_for()` returns an all-land field, so a
direct call paints a blank plate — the palette is reused, the code path cannot
be. `PLATE_LOOKS` documents the source of every colour.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent          # ggt_template/
ASSETS = ROOT / "assets"

ICON_ROOTS = ("icons/fluent_color", "icons/silhouette", "icons/system",
              "icons/props", "icons/extrude")
MODEL_ROOT = "models3d/props"
BLAST_ROOT = "blasts"

# v2 overlay kind ↔ the archive's own device handler (modules/refdevices.py).
# The two engines now name the same ten devices, so a story can be authored once.
DEVICE_MAP = {
    "wordmark": "WordmarkHook (refdevices.draw_wordmark)",
    "label": "MapLabel / LeaderLabel (draw_leaderlabel)",
    "capital": "MarkerOval (draw_marker)",
    "flag_card": "FlagCard (draw_flagcard)",
    "hex_badge": "IconBubble (draw_iconbubble)",
    "prop": "3D prop / IconBubble glyph (asset_registry.resolve_prop)",
    "blast": "Kenney blast plate (assets/blasts, extras._emit)",
    "route": "NeonLine (draw_neon)",
    "measure": "MeasureArrow (refdevices.draw_measure)",
    "danger": "Bloom (draw_bloom)",
}

# palette = modules/basemap_style.py paint_<style> defaults (kept identical so a
# v1 still and a v2 frame of the same plate read as the same look)
PLATE_LOOKS = {
    "blueprint": {"land": (42, 70, 118), "sea": (14, 30, 58),
                  "coast": (190, 219, 248), "grid": (86, 126, 178),
                  "grid_px": 96, "grain": 0.03, "vignette": 0.22,
                  "relief": 0.16, "source": "paint_blueprint"},
    "sepia": {"land": (198, 178, 142), "sea": (150, 158, 148),
              "coast": (108, 96, 74), "paper": (232, 219, 192),
              "grain": 0.035, "vignette": 0.24, "relief": 0.45,
              "source": "paint_sepia"},
    # Aged paper map: the satellite relief is kept only as a stain under a
    # warm sheet, with a heavier fibre grain than sepia. Any story can ask
    # for plate.state "parchment".
    "parchment": {"land": (214, 186, 138), "sea": (168, 176, 154),
                  "coast": (92, 70, 46), "paper": (236, 214, 170),
                  "grain": 0.055, "vignette": 0.28, "relief": 0.22,
                  "source": "parchment preset"},
    "dark": {"land": (20, 23, 28), "sea": (6, 9, 14),
             "coast": (120, 132, 146), "relief": 0.85, "grain": 0.015,
             "vignette": 0.35, "source": "paint_dark"},
    "satellite": {"source": "composite already sat (paint_satellite = no-op)"},
    "sand": {"land": (214, 196, 158), "sea": (168, 182, 176),
             "coast": (132, 112, 82), "paper": (226, 208, 172),
             "grain": 0.03, "vignette": 0.08, "relief": 0.22,
             "source": "parchment coast"},
}
PLATE_STYLES = tuple(PLATE_LOOKS)

_CACHE: dict = {}


def _find(rel: str) -> Path | None:
    p = ASSETS / rel
    return p if p.is_file() else None


def icon_path(name: str) -> Path | None:
    """First existing file for `name` across the archive's icon families."""
    if not name:
        return None
    for root in ICON_ROOTS:
        p = _find(f"{root}/{name}.png")
        if p is not None:
            return p
    return None


def model_path(name: str, yaw: int = 0) -> Path | None:
    """3D-baked prop with an optional yaw variant and its shadow plate."""
    base = ASSETS / MODEL_ROOT
    if not base.is_dir():
        return None
    names = []
    if yaw:
        names += [f"{name}_y{yaw:03d}", f"{name}_y{yaw}"]
    names.append(name)
    for stem in names:
        p = base / f"{stem}.png"
        if p.is_file():
            return p
    return None


def _load(path: Path) -> Image.Image:
    key = ("img", str(path))
    im = _CACHE.get(key)
    if im is None:
        im = Image.open(path).convert("RGBA")
        _CACHE[key] = im
    return im


def _tint(im: Image.Image, col) -> Image.Image:
    """Recolour a white/grey sprite to `col` keeping its own luminance + alpha."""
    a = np.asarray(im).astype(np.float32)
    lum = (a[:, :, :3] @ np.array([0.299, 0.587, 0.114], np.float32)) / 255.0
    out = np.empty_like(a)
    out[:, :, :3] = np.asarray(col, np.float32)[None, None, :] * lum[:, :, None]
    out[:, :, 3] = a[:, :, 3]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def prop_sprite(name: str, h_px: int, col=None, yaw: int = 0) -> Image.Image | None:
    """A prop for the v2 `prop` overlay: 3D bake first, then icon families."""
    name = (name or "").strip()
    if not name:
        return None
    # Curated PBR bakes and Fluent 3D keep their natural materials; never tint
    # an opaque sign alpha into a coloured disc or a person into a white blob.
    import premium_props
    premium = premium_props.sprite(name, int(h_px), yaw)
    if premium is not None:
        return premium
    src = None
    if name.startswith("model:"):
        src = model_path(name[6:], yaw)
    elif name.startswith("extrude:"):
        src = _find(f"icons/extrude/{name[8:]}.png")
    else:
        src = model_path(name, yaw) or icon_path(name)
    if src is None:
        return None
    im = _load(src)
    is3d = ("models3d" in str(src)) or "/extrude/" in str(src)
    if col is not None and not is3d:
        im = _tint(im, col)
    elif is3d:
        # the archive's own miniature materials: luminance of the render is kept
        # (highlights + ambient occlusion), the family tint goes over it.
        try:
            from modules.asset_registry import prop_material
            mat = prop_material(name.split(":")[-1], src)
            if mat:
                im = _tint(im, mat[1])
        except Exception:                                       # noqa: BLE001
            pass
    s = max(4, int(h_px))
    return im.resize((max(1, int(s * im.width / im.height)), s), Image.LANCZOS)


BLAST_SEQ = {
    "explosion": ["explosion00", "explosion03", "explosion06", "explosion08"],
    "smoke": ["blackSmoke00", "blackSmoke05", "blackSmoke10", "blackSmoke15", "blackSmoke20"],
    "fire": ["fire_01", "fire_02"],
    "spark": ["spark_01", "spark_02", "spark_03"],
}


def blast_sprite(look: str = "explosion", phase: float = 0.0) -> Image.Image:
    """An animation frame of a blast plate for `phase` in 0..1 (never blank)."""
    seq = BLAST_SEQ.get(look) or BLAST_SEQ["explosion"]
    i = int(round(max(0.0, min(1.0, phase)) * (len(seq) - 1)))
    for name in (seq[i], *seq):
        p = _find(f"{BLAST_ROOT}/{name}.png")
        if p is not None:
            im = _load(p)
            if im.getchannel("A").getextrema()[1] > 10:
                return im
    return Image.new("RGBA", (8, 8), (0, 0, 0, 0))


def _coast(mask: np.ndarray) -> np.ndarray:
    m = Image.fromarray((mask * 255).astype(np.uint8), "L")
    er = np.asarray(m.filter(ImageFilter.MinFilter(3)), np.float32) / 255.0
    edge = np.clip(mask.astype(np.float32) - er, 0.0, 1.0)
    return np.asarray(Image.fromarray((edge * 255).astype(np.uint8), "L")
                      .filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255.0


def plate_look(style: str, base: Image.Image, land: np.ndarray | None = None) -> Image.Image:
    """One of the archive's four plate looks over a v2 plate frame."""
    from v2core import plate as plate_mod                      # local: avoids a cycle
    spec = PLATE_LOOKS.get(style) or PLATE_LOOKS["satellite"]
    if style not in PLATE_LOOKS or style == "satellite":
        return base.convert("RGBA")
    if land is None:
        land = np.zeros((base.height, base.width), bool)
    arr = np.asarray(base.convert("RGB")).astype(np.float32)
    lum = arr @ np.array([0.299, 0.587, 0.114], np.float32)
    ref = float(np.median(lum[land])) if land.any() else float(np.median(lum)) or 1.0
    r = np.clip(lum / max(1.0, ref), 0.55, 1.45)
    relief = 1.0 - float(spec.get("relief", 0.3)) + float(spec.get("relief", 0.3)) * r
    sea = np.array(spec["sea"], np.float32)[None, None, :]
    landc = np.array(spec["land"], np.float32)[None, None, :]
    out = np.where(land[:, :, None], landc * relief[:, :, None], sea * relief[:, :, None])
    if style == "sepia":
        paper = np.array(spec.get("paper"), np.float32)[None, None, :] / 255.0
        out = out * (0.82 + 0.18 * paper)
    elif style == "parchment":
        paper = np.array(spec.get("paper"), np.float32)[None, None, :]
        out = out * 0.28 + paper * 0.72
    grid = spec.get("grid")
    if grid:
        g = max(8, int(spec.get("grid_px") or 96))
        gc = np.array(grid, np.float32)[None, None, :] * 0.62
        out[:, ::g, :] = np.maximum(out[:, ::g, :], gc)
        out[::g, :, :] = np.maximum(out[::g, :, :], gc)
    c = _coast(land)
    if c.any():
        out = out * (1 - c[:, :, None] * 0.9) + \
            np.array(spec["coast"], np.float32)[None, None, :] * (c[:, :, None] * 0.9)
    gr = float(spec.get("grain") or 0)
    if gr:
        rng = np.random.default_rng(31)
        out += (rng.normal(0.0, 1.0, out.shape[:2]).astype(np.float32) * 255.0 * gr)[:, :, None]
    vg = float(spec.get("vignette") or 0)
    if vg:
        h, w = out.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        rr = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        out *= (1.0 - vg * np.clip(rr - 0.40, 0, 1.7) ** 1.4)[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


IMAGE_ROOTS = ("graphics", "portraits", "portraits/cut", "QA", "emblems", "clouds")


# Illustrated plates the owner supplies. Until the PNG is there, the period
# bake of the same shot is the fallback.
SCENE_FALLBACK = {
    "illustrated/scene_charge.png": "period/diorama_charge.jpg",
    "illustrated/scene_archers.png": "period/diorama_bows.jpg",
    "illustrated/scene_village.png": "period/diorama_village.jpg",
    "illustrated/scene_forest.png": "period/diorama_forest.jpg",
    "illustrated/scene_stake.png": "period/diorama_stake.jpg",
}


def illustrated_path(name: str) -> Path | None:
    """The one lookup for a supplied drawing in assets/illustrated/.

    `name` may be bare (`joan_peasant`), carry a prefix (`fl:joan_peasant`),
    a folder (`illustrated/scene_forest.png`) or an extension. Used by
    premium_props.path (prop sprites), resolve_image (inline/scene images)
    and marks._illustrated (flight cards).
    """
    if not name:
        return None
    stem = Path(str(name).split(":")[-1]).name
    for cand in (stem, f"{stem}.png"):
        p = ASSETS / "illustrated" / cand
        if p.is_file():
            return p
    return None


def resolve_image(src: str) -> Path | None:
    """A real photo / archive still: workspace path, or relative to assets/."""
    if not src:
        return None
    ill = illustrated_path(src) if src.startswith("illustrated/") else None
    if ill is not None:
        return ill
    if src in SCENE_FALLBACK:
        src = SCENE_FALLBACK[src]
    p = Path(src)
    if p.is_absolute() and p.is_file():
        return p
    for root in IMAGE_ROOTS:
        q = ASSETS / root / src
        if q.is_file():
            return q
    q = ASSETS / src
    return q if q.is_file() else None


def load_image(src: str, max_px: int = 2400) -> Image.Image | None:
    """RGB image for an inset / archive card, downscaled to keep layout cheap."""
    p = resolve_image(src)
    if p is None:
        return None
    key = ("src", str(p), max_px)
    im = _CACHE.get(key)
    if im is None:
        im = Image.open(p).convert("RGB")
        if max(im.size) > max_px:
            k = max_px / max(im.size)
            im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))),
                           Image.LANCZOS)
        _CACHE[key] = im
    return im


def cover_crop(im: Image.Image, w: int, h: int) -> Image.Image:
    """Fill a w x h box without distortion (centre crop)."""
    k = max(w / im.width, h / im.height)
    im2 = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    x = (im2.width - w) // 2
    y = (im2.height - h) // 2
    return im2.crop((x, y, x + w, y + h))


def inventory() -> dict:
    """Count what the bridge can actually serve right now (truth, not a promise)."""
    def n(rel, pat="*.png"):
        d = ASSETS / rel
        return len(list(d.glob(pat))) if d.is_dir() else 0

    props = sorted({p.stem.split("_y")[0].replace("_shadow", "")
                    for p in (ASSETS / MODEL_ROOT).glob("*.png")}) \
        if (ASSETS / MODEL_ROOT).is_dir() else []
    return {
        "assets_root": str(ASSETS),
        "extrude_icons": n("icons/extrude"),
        "fluent_icons": n("icons/fluent_color"),
        "silhouette_icons": n("icons/silhouette"),
        "system_icons": n("icons/system"),
        "props_icons": n("icons/props"),
        "models3d_files": n(MODEL_ROOT),
        "models3d_props": len(props),
        "blast_files": n(BLAST_ROOT),
        "basemap_plates": len(list((ASSETS / "basemaps").glob("*.jpg"))),
        "plate_looks": list(PLATE_STYLES),
        "prop_names_sample": props[:12],
    }


def selfcheck() -> dict:
    """Every bridge path exercised once — used by `ggt.py bridge-check`."""
    out = {"prop_model": None, "prop_extrude": None, "prop_icon": None,
           "blast": {}, "plate_look": {}, "errors": []}
    for clean, key in (("model:car_sedan", "prop_model"), ("extrude:ship", "prop_extrude"),
                       ("cannon", "prop_icon")):
        try:
            s = prop_sprite(clean, 120)
            out[key] = None if s is None else list(s.size)
            if s is None:
                out["errors"].append(f"prop {clean} unresolved")
        except Exception as e:                                  # noqa: BLE001
            out["errors"].append(f"prop {clean}: {e}")
    for k in BLAST_SEQ:
        try:
            out["blast"][k] = list(blast_sprite(k, 0.5).size)
        except Exception as e:                                  # noqa: BLE001
            out["errors"].append(f"blast {k}: {e}")
    base = Image.new("RGB", (270, 480), (40, 90, 110))
    land = np.zeros((480, 270), bool)
    land[200:, :] = True
    for style in ("blueprint", "sepia", "dark"):
        try:
            im = plate_look(style, base, land)
            out["plate_look"][style] = [int(im.getpixel((10, 470))[0]),
                                        int(im.getpixel((10, 100))[0])]
        except Exception as e:                                  # noqa: BLE001
            out["errors"].append(f"plate {style}: {e}")
    return out


if __name__ == "__main__":
    print(json.dumps({"inventory": inventory(), "selfcheck": selfcheck()},
                     ensure_ascii=False, indent=1))
