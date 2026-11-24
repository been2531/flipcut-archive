#!/usr/bin/env python3
"""Fast matplotlib sanity check of the Cliopatria polities in both camera stages."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from shapely.geometry import box, shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bible_data as BD

STAGES = {
    "S1": (29.5, 39.5, 38.5),
    "S2": (25.0, 49.0, 46.5),
}


def merc(lat):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def cam(stage, w=1080, h=1920):
    lon0, lon1, top = STAGES[stage]
    yspan = (lon1 - lon0) * h / w
    ytop = merc(top)
    ybot = ytop - yspan

    def f(lon, lat):
        return ((lon - lon0) / (lon1 - lon0) * w, (ytop - merc(lat)) / yspan * h)
    return f, (lon1 - lon0, yspan, ytop, ybot)


def land():
    import shapefile
    from shapely.geometry import shape as shp
    reg = box(5.0, -2.0, 58.0, 50.0)      # 18.0 → 5.0: west plate (Italy/Sicily)
    gs = []
    r = shapefile.Reader("/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp")
    for s in r.iterShapes():
        b = s.bbox
        if b[2] < reg.bounds[0] or b[0] > reg.bounds[2] or b[3] < reg.bounds[1] or b[1] > reg.bounds[3]:
            continue
        g = shp(s.__geo_interface__)
        if not g.is_valid:
            g = g.buffer(0)
        gs.append(g.intersection(reg))
    return unary_union(gs)


def draw(ax, f, geom, color, alpha=0.75, ec="k", lw=0.6, hatch=None):
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type != "Polygon":
            continue
        xs, ys = zip(*[f(*c[:2]) for c in g.exterior.coords])
        ax.add_patch(MPoly(list(zip(xs, ys)), closed=True, facecolor=color, alpha=alpha,
                           edgecolor=ec, lw=lw, hatch=hatch, zorder=3))


def main():
    L = land()
    cases = [("egypt_1400", "S1", "#2E7D74"), ("israel_950", "S1", "#7E8F45"),
             ("israel_900", "S1", "#7E8F45"), ("assyria_722", "S2", "#5A6472"),
             ("babylon_586", "S2", "#394A80"), ("persia_539", "S2", "#7A3B52"),
             ("rome_100", "S2", "#8E2F33")]
    fig, axes = plt.subplots(2, 4, figsize=(16, 14))
    for ax, (key, st, col) in zip(axes.ravel(), cases):
        f, _ = cam(st)
        ax.set_facecolor("#0d2b3a")
        for g in getattr(L, "geoms", [L]):
            if g.geom_type == "Polygon":
                xs, ys = zip(*[f(*c[:2]) for c in g.exterior.coords])
                ax.add_patch(MPoly(list(zip(xs, ys)), closed=True, facecolor="#6b6a55",
                                   edgecolor="none", zorder=1))
        props, geom = BD.load(key)
        draw(ax, f, geom, col)
        # second polity for the two-kingdom cut
        if key == "israel_900":
            draw(ax, f, BD.load("judah_900")[1], "#B98A3C")
        if key == "assyria_722":
            draw(ax, f, BD.load("israel_900")[1], "none", alpha=0, ec="w", lw=1, hatch="//")
        if key == "persia_539":
            draw(ax, f, BD.load("babylon_586")[1], "none", alpha=0, ec="w", lw=1, hatch="//")
        x, y = f(35.2137, 31.7683)
        ax.plot([x], [y], "o", ms=6, color="#ffd27a")
        ax.text(x + 12, y, "JERUSALEM", color="#ffe6b0", fontsize=7)
        for nm, (lo, la) in {"Nineveh": (43.15, 36.36), "Babylon": (44.42, 32.54),
                             "Susa": (48.25, 32.19), "Thebes": (32.65, 25.7),
                             "Memphis": (31.25, 29.85), "Damascus": (36.29, 33.51),
                             "Samaria": (35.19, 32.28)}.items():
            px_, py_ = f(lo, la)
            if 0 < px_ < 1080 and 0 < py_ < 1920:
                ax.plot([px_], [py_], ".", ms=3, color="white")
                ax.text(px_ + 6, py_, nm, color="white", fontsize=6)
        ax.set_xlim(0, 1080)
        ax.set_ylim(1920, 0)
        ax.set_title(f"{key}  [{st}]  {props['area_km2']:,} km²")
        ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout()
    fig.savefig("/workspace/work/timelapse/out_bible_preview.png", dpi=70)
    print("ok")


if __name__ == "__main__":
    main()
