"""Camera motion continuity diagnostic (Before/After).

Measures, on the curve the renderer actually evaluates:
  * per-frame screen delta of the map (px/frame) and its frame-to-frame change
    (a velocity discontinuity shows up here as a spike that is not a hard cut),
  * per-frame zoom rate change (%/frame of hd),
  * the snap at every key boundary that is not an intended `hard` cut,
  * monotonicity of zoom inside `hold`/`glide` segments (the HOLD_BREATH
    round-trip appeared as a +then- sign flip inside one segment).

Usage:  python3 cam_diag.py before|after [--from 0 --to 15]
Writes: out/cam_diag_<tag>.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
FPS = 30

import sys as _sys
_sys.path.insert(0, str(ROOT))
import gv2  # noqa: E402


def _ease_u(x, kind):
    x = min(1.0, max(0.0, x))
    if kind == "whip":
        tau = 0.40
    elif kind == "glide":
        tau = 0.55
    else:
        return x
    return (1 - math.exp(-x / tau)) / (1 - math.exp(-1 / tau))


class CameraV2:
    """The removed v2 engine, kept here so the Before column is reproducible."""
    HOLD_BREATH = 0.105

    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k["t"])

    def core(self, t):
        return self._raw(t)

    def _raw(self, t):
        ks = self.keys
        i = 0
        for j, k in enumerate(ks):
            if k["t"] <= t:
                i = j
        k0 = ks[i]
        k1 = ks[i + 1] if i + 1 < len(ks) else None
        if k1 is None or k1["ease"] == "hard":
            return k0["lon"], k0["lat"], k0["hd"]
        u = _ease_u((t - k0["t"]) / max(1e-6, k1["t"] - k0["t"]), k1["ease"])
        lon = k0["lon"] + (k1["lon"] - k0["lon"]) * u
        lat = k0["lat"] + (k1["lat"] - k0["lat"]) * u
        hd = math.exp(math.log(k0["hd"]) + (math.log(k1["hd"]) - math.log(k0["hd"])) * u)
        dur = max(1e-6, k1["t"] - k0["t"])
        if k1["ease"] == "hold" and dur >= 0.9:
            uu = min(1.0, max(0.0, (t - k0["t"]) / dur))
            hd *= 1.0 - self.HOLD_BREATH * math.sin(math.pi * uu)
        return lon, lat, hd

    def at(self, t):
        lon, lat, hd = self._raw(t)
        w = 2 * math.pi * t / 7.3
        lat += hd * 0.035 * math.sin(w)
        lon += hd * 0.035 * math.cos(w) / max(0.25, math.cos(math.radians(lat)))
        return gv2.Cam(lon, lat, hd)


def _keys_v2(story, tl):
    keys = []
    for b, tb in zip(story["beats"], tl["beats"]):
        moves = b.get("cam", {}).get("moves")
        if moves:
            for i, m in enumerate(moves):
                ease = m[4] if len(m) > 4 else ("hold" if i == 0 else "glide")
                keys.append({"t": tb["t0"] + float(m[0]), "lon": float(m[1]),
                             "lat": float(m[2]), "hd": float(m[3]), "ease": ease})
        else:
            c = b["cam"]
            keys.append({"t": tb["t0"], "lon": c["lon"], "lat": c["lat"],
                         "hd": c["hd"], "ease": c.get("transition", "glide")})
    keys.sort(key=lambda k: k["t"])
    return CameraV2(keys)


def main(tag, t0=0.0, t1=15.0):
    sys.path.insert(0, str(ROOT))
    import gv2
    import render_v2
    story, tl = render_v2.load()
    if t1 is None or t1 > tl["total"]:
        t1 = tl["total"]
    if tag.startswith("before"):
        bak = ROOT / "story_v2.json.orig_backup"
        story = json.loads(bak.read_text())
        cam = _keys_v2(story, tl)
    else:
        cam = gv2.build_camera(story, tl)

    n = int(round((t1 - t0) * FPS)) + 1
    ts = [t0 + i / FPS for i in range(n)]
    hard = sorted(k["t"] for k in cam.keys if k.get("ease") == "hard")

    def is_hard_zone(t):
        return any(abs(t - h) < 0.14 for h in hard)

    cams = [cam.at(t) for t in ts]
    ref_lon, ref_lat = cams[0].lon, cams[0].lat
    pts = [c(ref_lon, ref_lat) for c in cams]        # screen pos of one fixed geo point

    disp = []                                        # px per frame
    zoom = []                                        # % hd per frame
    for i in range(1, n):
        dx = pts[i][0] - pts[i - 1][0]
        dy = pts[i][1] - pts[i - 1][1]
        disp.append(math.hypot(dx, dy))
        zoom.append(100.0 * (math.log(cams[i].hd / cams[i - 1].hd)))

    dv = []                                           # velocity discontinuity px/frame^2
    dz = []
    for i in range(1, len(disp)):
        if is_hard_zone(ts[i]) or is_hard_zone(ts[i + 1]):
            continue
        dv.append((abs(disp[i] - disp[i - 1]), ts[i]))
        dz.append((abs(zoom[i] - zoom[i - 1]), ts[i]))

    # key-boundary snap: velocity just before vs just after, only for non-hard
    snaps = []
    for k in cam.keys[1:]:
        t = k["t"]
        if k.get("ease") == "hard":
            continue
        if t < t0 + 0.04 or t > t1 - 0.04:
            continue
        e = 1.0 / 120
        a, b = pts_from(cam, ref_lon, ref_lat, t - e), pts_from(cam, ref_lon, ref_lat, t + e)
        va = math.hypot(a[0] - pts_from(cam, ref_lon, ref_lat, t - 3 * e)[0],
                        a[1] - pts_from(cam, ref_lon, ref_lat, t - 3 * e)[1]) / (2 * e) / FPS
        vb = math.hypot(pts_from(cam, ref_lon, ref_lat, t + 3 * e)[0] - b[0],
                        pts_from(cam, ref_lon, ref_lat, t + 3 * e)[1] - b[1]) / (2 * e) / FPS
        za = (math.log(cam.at(t).hd) - math.log(cam.at(t - 2 * e).hd)) / (2 * e) * 100
        zb = (math.log(cam.at(t + 2 * e).hd) - math.log(cam.at(t).hd)) / (2 * e) * 100
        snaps.append({"t": round(t, 2), "ease": k.get("ease"),
                      "dv_px_frame": round(abs(vb - va), 2),
                      "dz_pct_s": round(abs(zb - za), 1),
                      "v_in": round(va, 1), "v_out": round(vb, 1)})
    snaps.sort(key=lambda s: -s["dv_px_frame"])

    # zoom monotonicity inside hold / glide segments
    revs = []
    for k0, k1 in zip(cam.keys, cam.keys[1:]):
        if k1.get("ease") == "hard":
            continue
        if k1["t"] - k0["t"] < 0.5:
            continue
        m = max(4, int((k1["t"] - k0["t"]) * 30))
        hds = [cam.core(k0["t"] + (k1["t"] - k0["t"]) * j / (m - 1))[2] for j in range(m)]
        sgn = []
        for j in range(1, len(hds)):
            d = hds[j] - hds[j - 1]
            if abs(d) > 1e-6:
                sgn.append(1 if d > 0 else -1)
        flips = sum(1 for j in range(1, len(sgn)) if sgn[j] != sgn[j - 1])
        amp = (max(hds) - min(hds)) / min(hds) * 100
        if flips or amp > 20:
            revs.append({"t": round(k0["t"], 2), "ease": k1.get("ease"),
                         "dur": round(k1["t"] - k0["t"], 2),
                         "zoom_amp_pct": round(amp, 1), "sign_flips": flips})
    revs.sort(key=lambda r: -r["sign_flips"])

    doc = {
        "tag": tag, "window": [round(t0, 2), round(t1, 2)], "fps": FPS,
        "frames": n,
        "disp_px_frame": {"max": round(max(disp), 1), "p50": round(sorted(disp)[len(disp) // 2], 2),
                          "p99": round(sorted(disp)[int(len(disp) * 0.99)], 1)},
        "disp_jump_px": {"max": round(max(d[0] for d in dv), 1) if dv else None,
                         "at": round(max(dv)[1], 2) if dv else None,
                         "p99": round(sorted(d[0] for d in dv)[int(len(dv) * 0.99)], 1) if dv else None,
                         "count_over_8px": sum(1 for d in dv if d[0] > 8),
                         "worst": [{"jump": round(d, 1), "t": round(t, 2)} for d, t in sorted(dv, reverse=True)[:6]]},
        "zoom_jump_pct": {"max": round(max(d[0] for d in dz), 2) if dz else None,
                          "count_over_1pct": sum(1 for d in dz if d[0] > 1.0),
                          "worst": [{"jump": round(d, 2), "t": round(t, 2)} for d, t in sorted(dz, reverse=True)[:6]]},
        "key_snaps_worst": snaps[:6],
        "key_snap_max_px_frame": snaps[0]["dv_px_frame"] if snaps else None,
        "zoom_reversals": revs[:10],
        "zoom_reversal_count": sum(1 for r in revs if r["sign_flips"] > 0),
        "zoom_large_moves": len(revs),
    }
    (OUT / f"cam_diag_{tag}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    print(json.dumps(doc, indent=1, ensure_ascii=False))


def pts_from(cam, lon, lat, t):
    return cam.at(t)(lon, lat)


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "now"
    a = float(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0.0
    b = float(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else 15.0
    main(tag, a, b)
