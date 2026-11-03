#!/usr/bin/env python3
"""Low-res proxy stills for direction / election / face modules (no full flipcut render)."""
import os
import sys

TPL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TPL)
_BADGE = "/workspace/wt-pair1/packages/kinetic/public/host/ep/loop/badge1.png"
if not os.path.exists(_BADGE):
    os.makedirs(os.path.dirname(_BADGE), exist_ok=True)
    from PIL import Image
    Image.new("RGBA", (4, 4), (0, 0, 0, 0)).save(_BADGE)
if not os.path.exists("/workspace/next6/eng_test/b1/data/geo.pkl"):
    import pickle, numpy as np
    os.makedirs("/workspace/next6/eng_test/b1/data", exist_ok=True)
    ring = np.array([[-125.0, 49.0], [-66.0, 49.0], [-66.0, 25.0], [-125.0, 25.0], [-125.0, 49.0]])
    pickle.dump(dict(w50=[dict(iso="USA", name="United States", rings=[ring])], w10=[]),
                open("/workspace/next6/eng_test/b1/data/geo.pkl", "wb"))
if not os.path.exists(os.path.join(TPL, "data", "adm1.pkl")):
    import pickle
    os.makedirs(os.path.join(TPL, "data"), exist_ok=True)
    pickle.dump({}, open(os.path.join(TPL, "data", "adm1.pkl"), "wb"))
OUT = os.path.join(TPL, "demos", "proxy")
os.makedirs(OUT, exist_ok=True)

import skia
from PIL import Image as PILImage
from fc_constants import W, H
import fc_geo as G
import fc_cross_section as XS
import fc_before_after as BA
import fc_same_scale_compare as SSC
import fc_dot_density as DD
import fc_election as EL
import fc_cartoon_faces as CF

VIEW = G.V(106.0, 53.5, 1200.0)
PROXY_W = 540


def _bg(cv, view=None):
    """navy fill; with a view, draw a real commercial-OK basemap (EOX s2cloudless 2016, CC BY 4.0) under the actor."""
    cv.drawPaint(skia.Paint(Color=skia.Color(14, 22, 40)))
    if view is not None:
        _basemap(cv, view)


_EOX16 = "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"
_TCACHE = "/workspace/next6/eng_test/maps3/tiles/s2y16"


def _tile(z, x, y):
    import subprocess
    p = f"{_TCACHE}/{z}/{x}_{y}.jpg"
    if not (os.path.exists(p) and os.path.getsize(p) > 300):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        subprocess.run(["curl", "-s", "-f", "--max-time", "30", "-A", "FlipCut-map-render/1.0", "-o", p, _EOX16.format(z=z, x=x, y=y)])
    return p if os.path.exists(p) and os.path.getsize(p) > 300 else None


def _basemap(cv, view):
    import math
    import numpy as np
    import gt
    s = view[2]
    z = max(1, min(13, int(round(math.log2(s * 2 * math.pi / 384)))))
    n = 2 ** z
    def lon_of(xr): return math.degrees(xr)
    def lat_of(yr): return math.degrees(2 * math.atan(math.exp(yr)) - math.pi / 2)
    hx, hy = (W / 2) / s * 1.15, (H / 2) / s * 1.15
    lon0, lon1 = lon_of(view[0] - hx), lon_of(view[0] + hx)
    lat0, lat1 = lat_of(view[1] - hy), lat_of(view[1] + hy)
    tx = lambda lo: int((lo + 180) / 360 * n)
    ty = lambda la: int((1 - math.log(math.tan(math.radians(la)) + 1 / math.cos(math.radians(la))) / math.pi) / 2 * n)
    tlon = lambda X: X / n * 360 - 180
    tlat = lambda Y: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / n))))
    for X in range(tx(lon0), tx(lon1) + 1):
        for Y in range(ty(lat1), ty(lat0) + 1):
            p = _tile(z, X % n, Y)
            if not p:
                continue
            a = np.asarray(PILImage.open(p).convert("RGBA"))
            im = skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType)
            x0, y0 = gt.scr(view, tlon(X), tlat(Y)); x1, y1 = gt.scr(view, tlon(X + 1), tlat(Y + 1))
            cv.drawImageRect(im, skia.Rect.MakeLTRB(x0, y0, x1, y1), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=0.85))


def _frames_aral():
    """real co-registered before/after frames over the Aral Sea, z7: NASA GIBS MODIS Terra true colour 2000-08-20 (public domain)
    vs EOX s2cloudless 2016 (CC BY 4.0). (EOX 2017 returns blank tiles here.)"""
    import numpy as np
    out = []
    for yr, url in (("2000", "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/MODIS_Terra_CorrectedReflectance_TrueColor/default/2000-08-20/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpg"), ("2016", _EOX16)):
        fp = f"/workspace/pr2_proxy/frames/aral_{yr}.png"
        if not os.path.exists(fp):
            import subprocess
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            z, xs, ys = 7, range(84, 87), range(45, 48)
            mos = PILImage.new("RGB", (256 * len(xs), 256 * len(ys)))
            for i, x in enumerate(xs):
                for j, y in enumerate(ys):
                    tp = f"/tmp/_aral_{yr}_{x}_{y}.jpg"
                    subprocess.run(["curl", "-s", "-f", "--max-time", "30", "-A", "FlipCut-map-render/1.0", "-o", tp, url.format(z=z, x=x, y=y)])
                    if os.path.exists(tp):
                        mos.paste(PILImage.open(tp).convert("RGB"), (256 * i, 256 * j)); os.remove(tp)
            mos.save(fp)
        out.append({"file": fp, "year": yr})
    return out


def _actor(cls, *args, **kw):
    a = cls(*args, **kw)
    a.t0, a.t1 = args[0], args[1]
    return a


def _save(name, sf):
    path = os.path.join(OUT, name)
    arr = sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)  # surface is BGRA on Linux; plain toarray() swapped R/B
    PILImage.fromarray(arr).resize((PROXY_W, int(H * PROXY_W / W)), PILImage.LANCZOS).save(path)
    print(path)


def main():
    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv, VIEW)
    _actor(XS.CrossSectionFX, 0, 4, profile=[(0, 0), (20, 200), (40, 450), (60, 380)], water_depth_m=1642,
           map_line=[(105.5, 53.2), (106.5, 53.8)], depth_labels=[{"text": "1,642 m"}]).draw(cv, VIEW, 2.0)
    _save("cross_section_proxy.png", sf)

    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv)
    _actor(BA.BeforeAfterFX, 0, 4, frames=_frames_aral(), mode="split").draw(cv, VIEW, 2.0)
    _save("before_after_proxy.png", sf)

    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv, G.V(106.0, 53.5, 900.0))
    _actor(SSC.SameScaleCompareFX, 0, 4, anchor=(106, 53.5), regions=[{"name": "Baikal", "side_km": 80, "at": (106.2, 53.3)}]).draw(cv, G.V(106.0, 53.5, 900.0), 2.0)
    _save("same_scale_compare_proxy.png", sf)

    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    DV = G.V(105.5, 53.2, 400.0)
    _bg(cv, DV)
    _actor(DD.DotDensityFX, 0, 4, data="dot_sample.csv").draw(cv, DV, 2.0)
    _save("dot_density_proxy.png", sf)

    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv)
    _actor(EL.ElectionMapFX, 0, 4, results="results_primary.csv", as_of="As of Nov 4, 8:00 PM ET", flips=["FL"]).draw(cv, VIEW, 2.0)
    _save("election_map_proxy.png", sf)

    # cartoon_faces: dropped by user decision 2026-11-03 (module kept, off by default; not previewed)


if __name__ == "__main__":
    main()
