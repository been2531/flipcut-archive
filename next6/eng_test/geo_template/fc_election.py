"""fc_election — 2026 US midterm results choropleth + seat bar (Natural Earth / Census boundaries, public domain)."""
import math
import numpy as np
import skia
from fc_constants import W, H, clamp
import ggt_cinema_skills as CS
import fc_actors as FA
from fc_panel_util import make_label, register_extra_labels
import fc_election_data as ED

load_states = ED.load_states
load_results_csv = ED.load_results_csv
cross_check_csv = ED.cross_check_csv
gate_cross_check = ED.gate_cross_check

PARTY_FILL = dict(D=(72, 118, 198), R=(198, 92, 92), I=(140, 140, 150), U=(60, 68, 82))
NEUTRAL = (48, 56, 72)


def _merc_pt(lon, lat, lon0, lat0, sc):
    x = (lon - lon0) * sc * math.cos(math.radians(lat0))
    y = (lat - lat0) * sc
    return x, y


class ElectionMapFX(FA.FCActor):
    """US state choropleth; only called races coloured; flip pulse; seat bar + as-of stamp.
      results=path/to/results.csv, states_geojson=..., as_of='Nov 4, 8:00 PM ET', flips=[state codes]."""
    z = 33
    layer = "screen"
    phenomenon = True

    def __init__(s, t0, t1, results, states_geojson="us_states_simplified.geojson", as_of="", flips=None, **kw):
        kw.setdefault("fi", 0.15)
        kw.setdefault("fo", 0.25)
        super().__init__(t0, t1, **kw)
        s.results = load_results_csv(results)
        s.states = load_states(states_geojson)
        s.as_of = as_of or "As of — ET"
        s.flips = set(flips or [])
        s.lon0, s.lat0, s.sc = -96.0, 38.5, 1.0  # x*sc*18 px/deg: 12.5 put the US ~13,000 px wide
        extras = [
            make_label(s.as_of, W // 2, 100, size=36, delay=0.1),
            make_label("House 435 · Senate · Governors", W // 2, 168, size=34, delay=0.15),
        ]
        register_extra_labels(s, extras + ([dict(s.label)] if s.label else []))

    def _state_path(s, rings):
        pa = skia.Path()
        first = True
        for ring in rings:
            for i, (lon, lat) in enumerate(ring):
                x, y = _merc_pt(lon, lat, s.lon0, s.lat0, s.sc)
                sx = W * 0.5 + x * 18
                sy = H * 0.42 - y * 18
                if first:
                    pa.moveTo(sx, sy)
                    first = False
                else:
                    pa.lineTo(sx, sy)
            pa.close()
            first = True
        return pa

    def _seat_totals(s):
        h = {"D": 0, "R": 0, "I": 0}
        for row in s.results.values():
            if not row["called"]:
                continue
            p = row["party"]
            if row["house"]:
                h[p] = h.get(p, 0) + row["house"]
        return h

    def draw(s, cv, view, t):
        al = s.env(t)
        if not al:
            return
        dt = t - s.t0
        bob = s.bobv(dt)
        for st, rings in s.states.items():
            row = s.results.get(st, {})
            called = row.get("called", False)
            col = PARTY_FILL.get(row.get("party", "U"), NEUTRAL) if called else NEUTRAL
            pa = s._state_path(rings)
            cv.drawPath(pa, CS._st(col, 0.82 * al, 0))
            cv.drawPath(pa, CS._st((255, 255, 255), 0.35 * al, 1.2))
            if st in s.flips and called:
                pulse = 0.5 + 0.5 * math.sin(dt * 5.0)
                cv.drawPath(pa, CS._st((255, 230, 120), (0.25 + 0.35 * pulse) * al, 4.0))
        totals = s._seat_totals()
        bar_y = 222
        x = 120
        for p, c in (("D", PARTY_FILL["D"]), ("R", PARTY_FILL["R"])):
            w = max(20, totals.get(p, 0) * 2)
            bar = skia.Image.fromarray(np.full((16, int(w), 4), [*c, int(200 * al)], np.uint8), colorType=skia.kRGBA_8888_ColorType)
            cv.drawImageRect(bar, skia.Rect(x, bar_y, x + w, bar_y + 16), skia.SamplingOptions(skia.FilterMode.kLinear))
            x += w + 24
        import fc_panel_util as _PU; _PU.draw_extra_labels(s, cv, dt, bob, al)
        FA.draw_label(cv, s.label, dt, bob, al, s.f_lab)

