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


def _bg(cv):
    cv.drawPaint(skia.Paint(Color=skia.Color(14, 22, 40)))


def _actor(cls, *args, **kw):
    a = cls(*args, **kw)
    a.t0, a.t1 = args[0], args[1]
    return a


def _save(name, sf):
    path = os.path.join(OUT, name)
    arr = sf.makeImageSnapshot().toarray()
    PILImage.fromarray(arr).resize((PROXY_W, int(H * PROXY_W / W)), PILImage.LANCZOS).save(path)
    print(path)


def main():
    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv)
    _actor(XS.CrossSectionFX, 0, 4, profile=[(0, 0), (20, 200), (40, 450), (60, 380)], water_depth_m=1642,
           map_line=[(105.5, 53.2), (106.5, 53.8)], depth_labels=[{"text": "1,642 m"}]).draw(cv, VIEW, 2.0)
    _save("cross_section_proxy.png", sf)

    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv)
    _actor(BA.BeforeAfterFX, 0, 4, frames=[{"file": "frame_a.png", "year": "1984"}, {"file": "frame_b.png", "year": "2024"}], mode="split").draw(cv, VIEW, 2.0)
    _save("before_after_proxy.png", sf)

    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv)
    _actor(SSC.SameScaleCompareFX, 0, 4, anchor=(106, 53.5), regions=[{"name": "Baikal", "side_km": 80, "at": (106.2, 53.3)}]).draw(cv, VIEW, 2.0)
    _save("same_scale_compare_proxy.png", sf)

    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv)
    _actor(DD.DotDensityFX, 0, 4, data="dot_sample.csv").draw(cv, VIEW, 2.0)
    _save("dot_density_proxy.png", sf)

    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv)
    _actor(EL.ElectionMapFX, 0, 4, results="results_primary.csv", as_of="As of Nov 4, 8:00 PM ET", flips=["FL"]).draw(cv, VIEW, 2.0)
    _save("election_map_proxy.png", sf)

    sf = skia.Surface(W, H)
    cv = sf.getCanvas()
    _bg(cv)
    _actor(CF.CartoonCountryFaceFX, 0, 4, at=(106, 53.5), expression="shocked").draw(cv, VIEW, 2.0)
    _save("cartoon_faces_proxy.png", sf)


if __name__ == "__main__":
    main()
