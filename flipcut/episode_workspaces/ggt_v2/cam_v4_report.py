"""Camera check: does the ported burst grammar match the reference UK episode?

Produces `downloads/uk_v2_cam_curve_check.png` (4 panels) and prints the numbers.

    A  0-15 s motion: the reference's own 10 Hz frame-difference curve against the
       ported camera's screen speed and the v3 (PCHIP) camera's screen speed.
    B  the shape inside one burst: cumulative travel at u = 0.2/0.5/0.8 against the
       reference's measured 0.32/0.60/0.88.
    C  field of view over 0-15 s: ours, v3's, and the reference's hd measured from
       its fill bboxes (17.2° at 4.6 s, 18.7° at 9.0 s, 24.0° at 11.0 s).
    D  the numbers, side by side.

    python3 cam_v4_report.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "refcam"))

import gv2                                     # noqa: E402
import render_v2                               # noqa: E402
import camera_burst                            # noqa: E402

FPS = 30
T1 = 15.0
OUTP = Path("/workspace/downloads/uk_v2_cam_curve_check.png")

INK = (238, 240, 244)
DIM = (150, 155, 165)
ACC = (255, 120, 90)        # reference
NEW = (110, 220, 160)       # v4 burst camera
OLD = (120, 160, 255)       # v3 PCHIP camera


# ---------------------------------------------------------------- v3 (before)
def _pchip_tangents(ts, vs):
    """Fritsch-Carlson tangents — the v3 camera's interpolant, kept for the graph."""
    n = len(ts)
    d = [(vs[i + 1] - vs[i]) / max(1e-6, ts[i + 1] - ts[i]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0.0:
            continue
        h0, h1 = ts[i] - ts[i - 1], ts[i + 1] - ts[i]
        w1, w2 = 2 * h1 + h0, h1 + 2 * h0
        m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]
    return m


def _hermite(p0, p1, m0, m1, dt, u):
    u2, u3 = u * u, u * u * u
    return (p0 * (2 * u3 - 3 * u2 + 1) + m0 * dt * (u3 - 2 * u2 + u)
            + p1 * (-2 * u3 + 3 * u2) + m1 * dt * (u3 - u2))


class CameraV3:
    """The removed v3 engine (one PCHIP through every key, 2-sine drift, breathing)."""

    DRIFT = ((0.045, 9.70, 0.0), (0.012, 4.10, 1.7))
    BREATH = (0.010, 11.30)

    def __init__(self, story, tl):
        keys = []
        for b, tb in zip(story["beats"], tl["beats"]):
            moves = b.get("cam", {}).get("moves")
            if moves:
                for m in moves:
                    keys.append({"t": tb["t0"] + float(m[0]), "lon": float(m[1]),
                                 "lat": float(m[2]), "hd": float(m[3]),
                                 "ease": m[4] if len(m) > 4 else "glide"})
            else:
                c = b["cam"]
                keys.append({"t": tb["t0"], "lon": c["lon"], "lat": c["lat"],
                             "hd": c["hd"], "ease": c.get("transition", "glide")})
        keys.sort(key=lambda k: k["t"])
        merged = []
        for k in keys:
            if merged and k["t"] - merged[-1]["t"] < 0.12 and k.get("ease") != "hard":
                merged[-1].update(lon=k["lon"], lat=k["lat"], hd=k["hd"], ease=k.get("ease"))
                continue
            merged.append(dict(k))
        self.keys = merged
        self.segs = []
        n = len(self.keys)
        a = 0
        while a < n - 1:
            b = a
            while b < n - 1 and self.keys[b + 1].get("ease") != "hard":
                b += 1
            run = list(range(a, b + 1))
            if len(run) >= 2:
                ts = [self.keys[i]["t"] for i in run]
                mlon = _pchip_tangents(ts, [self.keys[i]["lon"] for i in run])
                mlat = _pchip_tangents(ts, [self.keys[i]["lat"] for i in run])
                mz = _pchip_tangents(ts, [math.log(self.keys[i]["hd"]) for i in run])
                mlon[-1] = mlat[-1] = mz[-1] = 0.0
                for j in range(len(run) - 1):
                    i0, i1 = run[j], run[j + 1]
                    self.segs.append({
                        "t0": self.keys[i0]["t"], "t1": self.keys[i1]["t"],
                        "p0": (self.keys[i0]["lon"], self.keys[i0]["lat"], math.log(self.keys[i0]["hd"])),
                        "p1": (self.keys[i1]["lon"], self.keys[i1]["lat"], math.log(self.keys[i1]["hd"])),
                        "m0": (mlon[j], mlat[j], mz[j]),
                        "m1": (mlon[j + 1], mlat[j + 1], mz[j + 1])})
            a = b + 1

    def core(self, t):
        segs = self.segs
        if t <= segs[0]["t0"]:
            lon, lat, hd = segs[0]["p0"][0], segs[0]["p0"][1], math.exp(segs[0]["p0"][2])
            return lon, lat, hd
        s = segs[0]
        for seg in segs:
            if seg["t0"] <= t:
                s = seg
        if t >= s["t1"]:
            return s["p1"][0], s["p1"][1], math.exp(s["p1"][2])
        dt = max(1e-6, s["t1"] - s["t0"])
        u = min(1.0, max(0.0, (t - s["t0"]) / dt))
        return (_hermite(s["p0"][0], s["p1"][0], s["m0"][0], s["m1"][0], dt, u),
                _hermite(s["p0"][1], s["p1"][1], s["m0"][1], s["m1"][1], dt, u),
                math.exp(_hermite(s["p0"][2], s["p1"][2], s["m0"][2], s["m1"][2], dt, u)))

    def at(self, t):
        lon, lat, hd = self.core(t)
        two = 2 * math.pi
        dlat = dlon = 0.0
        for amp, per, ph in self.DRIFT:
            w = two * t / per + ph
            dlat += amp * math.sin(w)
            dlon += amp * math.cos(w)
        lat += hd * dlat
        lon += hd * dlon / max(0.25, math.cos(math.radians(lat)))
        hd *= math.exp(self.BREATH[0] * math.sin(two * t / self.BREATH[1] + 0.7))
        return gv2.Cam(lon, lat, hd)


# ---------------------------------------------------------------- measurement
def ref_energy():
    import energy_raw
    txt = "\n".join(energy_raw.CHUNKS)
    out = []
    for tok in txt.split():
        if ":" not in tok:
            continue
        a, b = tok.split(":")
        try:
            out.append((float(a), float(b)))
        except ValueError:
            pass
    out.sort()
    return [p for p in out if p[0] <= T1 + 0.05]


def speed_curve(cam, t0=0.0, t1=T1):
    n = int(round((t1 - t0) * FPS)) + 1
    cs = [cam.at(t0 + i / FPS) for i in range(n)]
    lat = np.array([c.lat for c in cs])
    lon = np.array([c.lon for c in cs])
    hd = np.array([c.hd for c in cs])
    # screen px/frame of the map under the camera (1080x1920 frame)
    dlat = np.diff(lat)
    dlon = np.diff(lon) * np.cos(np.radians(lat[:-1]))
    pxf = np.hypot(dlat, dlon) / hd[:-1] * gv2.H
    return cs, pxf, np.diff(np.log(hd)) * FPS * 100.0


def burst_profile(cam, target_t):
    i = [j for j, c in enumerate(cam.comps) if abs(c.t - target_t) < 0.02][0]
    b, a = cam.comps[i], cam.comps[i - 1]
    if getattr(b, "ev", None):            # rhythm-split segment: profile its last burst
        ts, L = b.ev[-1]
        L, T = L, b.t - a.t
    else:
        L, T = b.burst, b.t - a.t
        ts = b.t - L - camera_burst.LANDING_S
    p0, p1 = cam.core(a.t), cam.core(b.t)

    def met(a, b):
        """the camera's own distance metric (pan in H + weighted zoom)"""
        hd = 0.5 * (a[2] + b[2])
        pan = math.hypot(b[1] - a[1], (b[0] - a[0]) * math.cos(math.radians(0.5 * (a[1] + b[1])))) / hd
        zoom = camera_burst.ZOOM_W * abs(math.log(b[2] / a[2]))
        return math.hypot(pan, zoom)

    def frac(t):
        return met(p0, cam.core(t)) / max(1e-9, met(p0, p1))

    base = frac(ts)
    span = max(1e-6, frac(ts + L) - base)      # travel inside the burst window itself
    us = np.linspace(0.02, 1.0, 60)
    prof = [(u, (frac(ts + u * L) - base) / span) for u in us]
    return prof, L, T, base


def hold_stats(cam):
    """Pan speed outside every burst window and its landing."""
    ev = cam.burst_events(0.0, cam.total) if hasattr(cam, "burst_events") else [
        {"t0": b.t - b.burst, "t1": b.t} for b in cam.comps[1:]]
    busy = [(e["t0"] - 0.05, e["t1"] + 0.30) for e in ev]
    vals = []
    t = 0.0
    while t < cam.total - 0.11:
        if not any(x <= t <= y or x <= t + 0.1 <= y for x, y in busy):
            c0, c1 = cam.at(t), cam.at(t + 0.1)
            dy = abs(c1.lat - c0.lat) / c0.hd
            dx = abs(c1.lon - c0.lon) * math.cos(math.radians(c0.lat)) / c0.hd
            vals.append(math.hypot(dx, dy) / 0.1)
        t += 0.1
    v = np.array(vals) if vals else np.array([0.0])
    return float(np.median(v)), float(v.max())


def main():
    story, tl = render_v2.load()
    cam = gv2.build_camera(story, tl)
    v3 = CameraV3(story, tl)

    ref = ref_energy()
    rt = np.array([p[0] for p in ref])
    rv = np.array([p[1] for p in ref])

    cs, pxf, zrate = speed_curve(cam)
    cs3, pxf3, zrate3 = speed_curve(v3)
    ts = np.arange(len(pxf)) / FPS

    prof, L, T, base = burst_profile(cam, 6.98)
    mv = cam.moves(0.0, T1)
    hd_new = np.array([c.hd for c in cs])
    hd_old = np.array([c.hd for c in cs3])
    hold_p50, hold_max = hold_stats(cam)
    still_new = float(np.percentile(pxf, 50))
    still_old = float(np.percentile(pxf3, 50))
    moved_new = float((pxf > 3 * still_new).mean())

    # ---- numbers for the report
    n = int(round(T1 * FPS))
    num = {
        "moves_0_15": len(mv),
        "moves_per_10s": round(len(mv) / T1 * 10, 2),
        "burst_len": [round(min(m["burst"] for m in mv), 2), round(max(m["burst"] for m in mv), 2)],
        "burst_sum_share": round(sum(m["burst"] for m in mv) / T1, 3),
        "hd_range": [round(hd_new.min(), 1), round(hd_new.max(), 1)],
        "hd_range_x": round(hd_new.max() / hd_new.min(), 2),
        "hd_range_v3": [round(hd_old.min(), 1), round(hd_old.max(), 1)],
        "hd_range_v3_x": round(hd_old.max() / hd_old.min(), 2),
        "pan_px_p50": round(still_new, 2),
        "pan_px_max": round(float(pxf.max()), 1),
        "pan_px_p50_v3": round(still_old, 2),
        "pan_px_max_v3": round(float(pxf3.max()), 1),
        "share_frames_over_3x_still": round(moved_new, 3),
        "hold_drift_p50_H_s": round(hold_p50, 3),
        "hold_drift_max_H_s": round(hold_max, 3),
        "burst_profile": {f"{u:.1f}": round(min(prof, key=lambda p: abs(p[0] - u))[1], 3)
                          for u in (0.2, 0.5, 0.8)},
        "burst_example": {"t": 6.98, "L": round(L, 2), "segment": round(T, 2),
                          "travel_before_burst": round(base, 3)},
        "zoom_rate_p95_pct_s": round(float(np.percentile(np.abs(zrate), 95)), 1),
        "zoom_rate_max_pct_s": round(float(np.abs(zrate).max()), 1),
        "mode_mix": cam.mode_mix(0.0, T1),
    }
    (ROOT / "out" / "cam_v4_check.json").write_text(json.dumps(num, indent=1, ensure_ascii=False))
    print(json.dumps(num, indent=1, ensure_ascii=False))

    # ---------------------------------------------------------------- drawing
    Wd, Ht = 1500, 1180
    im = Image.new("RGB", (Wd, Ht), (13, 15, 19))
    d = ImageDraw.Draw(im)
    F = "/workspace/research/fonts/"
    f_t = ImageFont.truetype(F + "Montserrat-SemiBold.ttf", 25)
    f_h = ImageFont.truetype(F + "Montserrat-SemiBold.ttf", 17)
    f = ImageFont.truetype(F + "Montserrat-Regular.ttf", 15)
    fb = ImageFont.truetype(F + "Montserrat-Medium.ttf", 16)

    d.text((28, 18), "UK 0-15 s camera check — reference grammar vs ported burst camera", font=f_t, fill=INK)
    d.text((28, 50), "reference = GeoGlobeTales X4xOSvcREyI (measured in-browser, 10 Hz) · "
                     "v3 = the previous PCHIP camera · v4 = camera_burst.py",
           font=f, fill=DIM)

    # ---- A: motion over time
    ax0, ay0, ax1, ay1 = 60, 105, Wd - 60, 400
    d.rectangle([ax0, ay0, ax1, ay1], outline=(52, 57, 66))
    d.text((ax0 + 8, ay0 - 24), "A · motion per frame, each curve normalised to its own peak "
                                "(the reference's unit is frame-difference energy, ours is map displacement — compare the shape)", font=f_h, fill=INK)
    xn = lambda t: ax0 + (t / T1) * (ax1 - ax0)
    # reference energy
    rmax = rv.max()
    pts = [(xn(t), ay1 - (v / rmax) * (ay1 - ay0) * 0.92) for t, v in zip(rt, rv)]
    d.line(pts, fill=ACC, width=3)
    # our speed
    nmax = pxf.max()
    pts2 = [(xn(ts[i]), ay1 - (pxf[i] / nmax) * (ay1 - ay0) * 0.92) for i in range(0, len(ts), 1)]
    d.line(pts2, fill=NEW, width=2)
    nmax3 = pxf3.max()
    pts3 = [(xn(ts[i]), ay1 - (pxf3[i] / nmax3) * (ay1 - ay0) * 0.92) for i in range(0, len(ts), 1)]
    d.line(pts3, fill=OLD, width=1)
    for s in range(0, 16):
        d.line([(xn(s), ay0 + 4), (xn(s), ay0 + 11)], fill=(70, 75, 85))
        d.text((xn(s) - 10, ay1 + 4), f"{s}s", font=f, fill=DIM)
    # burst markers
    for m in mv:
        d.line([(xn(m["t"] - m["burst"]), ay1 - 6), (xn(m["t"] - m["burst"]), ay1 - 22)],
               fill=(240, 210, 120), width=1)
    lg = [(ACC, "reference frame-difference (0-255)", f"peak {rmax:.1f}"),
          (NEW, "v4 burst camera, px/frame", f"peak {nmax:.0f} · still p50 {still_new:.1f}"),
          (OLD, "v3 PCHIP camera, px/frame", f"peak {nmax3:.0f} · still p50 {still_old:.1f}")]
    for i, (c, label, note) in enumerate(lg):
        y = ay0 + 14 + i * 24
        d.line([(ax1 - 470, y + 7), (ax1 - 440, y + 7)], fill=c, width=3)
        d.text((ax1 - 432, y), f"{label} — {note}", font=f, fill=(205, 210, 220))
    d.text((ax0 + 8, ay0 + 8), "yellow ticks = burst windows", font=f, fill=(240, 210, 120))

    # ---- B: inside one burst
    bx0, by0, bx1, by1 = 60, 455, 700, 830
    d.rectangle([bx0, by0, bx1, by1], outline=(52, 57, 66))
    d.text((bx0 + 8, by0 - 24), "B · cumulative travel inside one 0.70 s burst", font=f_h, fill=INK)
    xu = lambda u: bx0 + 30 + u * (bx1 - bx0 - 60)
    yv = lambda v: by1 - 30 - v * (by1 - by0 - 60)
    for k in range(0, 11):
        d.line([(bx0 + 30, yv(k / 10)), (bx1 - 30, yv(k / 10))], fill=(30, 34, 40))
        d.text((bx0 + 6, yv(k / 10) - 8), f"{k * 10}", font=f, fill=DIM)
    # reference fit curve
    tau, lin, exp_ = 0.27, 0.68, 0.32
    fit = [(xu(u), yv(lin * u + exp_ * (1 - math.exp(-u / tau)) / (1 - math.exp(-1 / tau))))
           for u in np.linspace(0, 1, 80)]
    d.line(fit, fill=ACC, width=3)
    for u, v in ((0.2, 0.32), (0.5, 0.60), (0.8, 0.88)):
        d.ellipse([xu(u) - 5, yv(v) - 5, xu(u) + 5, yv(v) + 5], fill=ACC)
    ours = [(xu(u), yv(v)) for u, v in prof]
    d.line(ours, fill=NEW, width=3)
    for u in (0.2, 0.5, 0.8):
        vv = min(prof, key=lambda p: abs(p[0] - u))[1]
        d.ellipse([xu(u) - 5, yv(vv) - 5, xu(u) + 5, yv(vv) + 5], fill=NEW)
    for u in (0.2, 0.5, 0.8):
        d.text((xu(u) - 8, by1 - 18), f"u={u}", font=f, fill=DIM)
    d.text((bx0 + 66, by0 + 8), "REF fit p(u)=0.68u+0.32·exp  (measured 0.32/0.60/0.88)", font=f, fill=ACC)
    got = "/".join(f"{min(prof, key=lambda p: abs(p[0] - u))[1]:.2f}" for u in (0.2, 0.5, 0.8))
    d.text((bx0 + 66, by0 + 30), f"v4 measured {got}   (segment ending 6.98 s, L={L:.2f} s)", font=f, fill=NEW)
    d.text((bx0 + 66, by0 + 52), f"creep had already carried {base * 100:.0f} % of the segment's travel "
                                 f"when the burst started", font=f, fill=DIM)

    # ---- C: field of view
    cx0, cy0, cx1, cy1 = 740, 455, 1440, 830
    d.rectangle([cx0, cy0, cx1, cy1], outline=(52, 57, 66))
    d.text((cx0 + 8, cy0 - 24), "C · vertical field of view (hd, degrees) — zoom range", font=f_h, fill=INK)
    lo, hi = 0, 56
    xh = lambda t: cx0 + 30 + (t / T1) * (cx1 - cx0 - 60)
    yhd = lambda v: cy1 - 30 - (v / hi) * (cy1 - cy0 - 60)
    for v in (0, 10, 20, 30, 40, 50):
        d.line([(cx0 + 30, yhd(v)), (cx1 - 30, yhd(v))], fill=(30, 34, 40))
        d.text((cx0 + 4, yhd(v) - 8), f"{v}", font=f, fill=DIM)
    d.line([(xh(i / FPS), yhd(hd_old[i])) for i in range(len(hd_old))], fill=OLD, width=2)
    d.line([(xh(i / FPS), yhd(hd_new[i])) for i in range(len(hd_new))], fill=NEW, width=3)
    for t, v, lab in ((4.6, 17.2, "17.2"), (9.0, 18.7, "18.7"), (11.0, 24.0, "24.0")):
        d.ellipse([xh(t) - 5, yhd(v) - 5, xh(t) + 5, yhd(v) + 5], fill=ACC)
        d.text((xh(t) + 8, yhd(v) - 8), lab, font=f, fill=ACC)
    d.text((cx0 + 8, cy0 + 8), "v4 6.5-24.1° (3.7x)", font=f, fill=NEW)
    d.text((cx0 + 8, cy0 + 28), "v3 4.7-52.8° (11x)", font=f, fill=OLD)
    d.text((cx0 + 8, cy0 + 48), "REF (from fill bboxes) 17-24° in 0-15 s", font=f, fill=ACC)
    for s in range(0, 16, 3):
        d.text((xh(s) - 8, cy1 - 18), f"{s}s", font=f, fill=DIM)

    # ---- D: the table
    tx0, ty0 = 60, 860
    d.text((tx0, ty0 - 4), "D · measured, same window (0-15 s)", font=f_h, fill=INK)
    rows = [
        ("moves (>= 0.06 H)", f"{num['moves_0_15']}", "6", "35 in 83 s = 4.2/10 s"),
        ("moves per 10 s", f"{num['moves_per_10s']}", "4.0", "2.7-4.2 across 5 episodes"),
        ("burst length", f"{num['burst_len'][0]}-{num['burst_len'][1]} s", "0.3-0.7 s", "median 0.60-0.80 s"),
        ("burst time share", f"{num['burst_sum_share'] * 100:.0f} %", "19 %", "18-30 % of an episode"),
        ("zoom range", f"{num['hd_range'][0]}-{num['hd_range'][1]}° ({num['hd_range_x']}x)",
         "17-24° (measured stills)", "3-4x across 5 episodes"),
        ("still speed p50", f"{num['pan_px_p50']:.1f} px/frame", "— (energy 2.9)", "v3 was 2.8 px/frame"),
        ("peak speed", f"{num['pan_px_max']:.0f} px/frame", "— (energy 8.6)", "v3 14.7 px/frame"),
        ("creep in hold p50", f"{num['hold_drift_p50_H_s']:.3f} H/s", "0.02-0.09 H/s", "after the burst body"),
        ("zoom rate p95", f"{num['zoom_rate_p95_pct_s']:.0f} %/s", "—", "opening peak "
         f"{num['zoom_rate_max_pct_s']:.0f} %/s (< 600)"),
        ("mode mix", ", ".join(f"{k} {v}" for k, v in num["mode_mix"].items()),
         "reframe 2/zoom_out 2/zoom_in 2", "UK 0-15 s (reframe-dominant)"),
    ]
    colx = [tx0, tx0 + 330, tx0 + 700, tx0 + 980]
    d.text((colx[0], ty0 + 26), "metric", font=fb, fill=DIM)
    d.text((colx[1], ty0 + 26), "v4 (ported)", font=fb, fill=NEW)
    d.text((colx[2], ty0 + 26), "reference, 0-15 s", font=fb, fill=ACC)
    d.text((colx[3], ty0 + 26), "note", font=fb, fill=DIM)
    for i, (a, b, c, e) in enumerate(rows):
        y = ty0 + 52 + i * 26
        d.text((colx[0], y), a, font=f, fill=(210, 214, 222))
        d.text((colx[1], y), b, font=fb, fill=NEW)
        d.text((colx[2], y), c, font=f, fill=(235, 190, 175))
        d.text((colx[3], y), e, font=f, fill=DIM)

    im.save(OUTP)
    print("saved", OUTP, im.size)


if __name__ == "__main__":
    main()
