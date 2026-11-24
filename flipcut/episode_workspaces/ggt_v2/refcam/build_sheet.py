"""Build the deliverable sheet + summary JSON for the reference camera analysis (v2)."""
from __future__ import annotations
import json, math, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import gridspec

sys.path.insert(0, "/workspace/work/ggt_v2/refcam")
from energy_raw import CHUNKS
from audio_vad import load_audio, envelope, speech_mask, segments

FPS = 10.0
HOLE = (8.0, 16.4)          # reference audio/frames capture hole


def energy():
    t, v = [], []
    for ch in CHUNKS:
        for tok in ch.split():
            a, b = tok.split(":")
            t.append(float(a)); v.append(float(b))
    t, v = np.array(t), np.array(v)
    o = np.argsort(t)
    t, v = t[o], v[o]
    g = np.arange(0, 83.4, 1 / FPS)
    e = np.interp(g, t, v, left=0, right=0)
    pad = np.pad(e, 1, mode="edge")
    e = np.array([np.median(pad[i:i + 3]) for i in range(len(e))])
    return g, e


def rolling_med(x, k):
    pad = k // 2
    xp = np.pad(x, (pad, pad), mode="edge")
    return np.array([np.median(xp[i:i + k]) for i in range(len(x))])


def moves_of(g, e, thr_floor=3.0):
    base = rolling_med(e, 31)
    thr = np.maximum(thr_floor, 1.6 * base)
    on = e > thr
    for i in range(1, len(on) - 1):
        if not on[i] and on[i - 1] and on[i + 1]:
            on[i] = True
    out = []
    i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            seg = e[i:j]
            if (j - i) >= 3:
                out.append(dict(i0=i, i1=j, t0=float(g[i]), t1=float(g[min(j, len(e) - 1)]),
                                dur=(j - i) / FPS, peak=float(seg.max()),
                                peak_t=float(g[i + int(np.argmax(seg))]),
                                area=float(seg.sum() / FPS)))
            i = j
        else:
            i += 1
    return out, base, thr


def freezes_of(g, e, thr=0.05, min_len=0.3):
    out = []
    i = 0
    while i < len(e):
        if e[i] <= thr:
            j = i
            while j < len(e) and e[j] <= thr:
                j += 1
            if (j - i) / FPS >= min_len:
                out.append((float(g[i]), float(g[min(j, len(e) - 1)]), float((j - i) / FPS)))
            i = j
        else:
            i += 1
    return out


def main():
    g, e = energy()
    mv, base, thr = moves_of(g, e)
    frz = freezes_of(g, e)

    # speed profile averaged over moves
    n = 20
    stack = []
    for m in mv:
        seg = e[m["i0"]:m["i1"]]
        if len(seg) < 5 or seg.sum() <= 0:
            continue
        u = np.linspace(0, 1, len(seg))
        stack.append(np.interp(np.linspace(0, 1, n), u, seg / seg.max()))
    prof = np.median(np.array(stack), axis=0)
    cnt = len(stack)
    uu = np.linspace(0, 1, n)

    # per-move displacement percentiles
    p20, p50, p80, pk = [], [], [], []
    for m in mv:
        if m["dur"] < 0.6:            # short events quantise badly at 10 Hz
            continue
        seg = e[m["i0"]:m["i1"]]
        c = np.cumsum(seg); c /= c[-1]
        k = len(seg) - 1
        p20.append(c[int(round(0.2 * k))]); p50.append(c[int(round(0.5 * k))])
        p80.append(c[int(round(0.8 * k))])
        pk.append((m["peak_t"] - m["t0"]) / m["dur"])
    p20, p50, p80, pk = map(np.array, (p20, p50, p80, pk))

    # 2-component easing that reproduces the measured percentiles
    # p(u) = a*u + (1-a)*(1-exp(-u/tau))/(1-exp(-1/tau))
    best = None
    for a in np.arange(0.0, 1.001, 0.01):
        for tau in np.arange(0.06, 0.5, 0.01):
            e_ = (1 - np.exp(-uu / tau)) / (1 - np.exp(-1 / tau))
            p = a * uu + (1 - a) * e_
            err = (np.interp(0.2, uu, p) - np.median(p20)) ** 2 + \
                  (np.interp(0.5, uu, p) - np.median(p50)) ** 2 + \
                  (np.interp(0.8, uu, p) - np.median(p80)) ** 2
            if best is None or err < best[0]:
                best = (err, a, tau)
    _, a_lin, tau = best
    ease = (1 - np.exp(-uu / tau)) / (1 - np.exp(-1 / tau))
    p2 = a_lin * uu + (1 - a_lin) * ease
    v2 = np.gradient(p2, uu); v2 /= v2.max()

    # drift floor: energy outside moves
    mask_still = np.ones(len(e), bool)
    for m in mv:
        mask_still[m["i0"]:m["i1"]] = False
    still_e = e[mask_still]
    dead = float((still_e < 0.3).mean())
    drift = float(((still_e >= 0.3) & (still_e < 3.0)).mean())

    # speech
    aa, sr = load_audio()
    ts_, env = envelope(aa, sr)
    on = speech_mask(ts_, env)
    segs = segments(ts_, on)

    gaps = [b["t0"] - a["t1"] for a, b in zip(mv[:-1], mv[1:])]
    lead = []
    for m in mv:
        if HOLE[0] <= m["t0"] <= HOLE[1]:
            continue
        cand = [s for s in segs if abs(s[0] - m["t0"]) < 1.2]
        if cand:
            s = min(cand, key=lambda x: abs(x[0] - m["t0"]))
            lead.append(m["t0"] - s[0])

    summary = dict(
        duration=83.301, n_moves=len(mv),
        move_dur_median=float(np.median([m["dur"] for m in mv])),
        move_dur_p25=float(np.percentile([m["dur"] for m in mv], 25)),
        move_dur_p75=float(np.percentile([m["dur"] for m in mv], 75)),
        move_dur_min=float(min(m["dur"] for m in mv)),
        move_dur_max=float(max(m["dur"] for m in mv)),
        motion_share=float(sum(m["dur"] for m in mv) / 83.3),
        peak_energy=float(max(m["peak"] for m in mv)),
        median_peak=float(np.median([m["peak"] for m in mv])),
        p20=float(np.median(p20)), p50=float(np.median(p50)), p80=float(np.median(p80)),
        peak_frac=float(np.median(pk)),
        ease=dict(linear_share=float(a_lin), exp_share=float(1 - a_lin), tau=float(tau)),
        freezes=[dict(t0=f[0], t1=f[1], dur=f[2]) for f in frz],
        freeze_total=float(sum(f[2] for f in frz)),
        still_energy_median=float(np.median(still_e)),
        dead_share=dead, drift_share=drift,
        gap_median=float(np.median(gaps)),
        moves=[dict(t0=round(m["t0"], 2), t1=round(m["t1"], 2), dur=round(m["dur"], 2),
                    peak=round(m["peak"], 1)) for m in mv],
        speech_segments=[(round(s, 2), round(t, 2)) for s, t in segs],
        lead_median=float(np.median(lead)) if lead else None, lead_n=len(lead),
        lead_values=[round(x, 2) for x in lead],
    )
    print(json.dumps({k: v for k, v in summary.items() if k not in ("moves",)},
                     indent=1, ensure_ascii=False))

    fig = plt.figure(figsize=(16, 21), dpi=110)
    gs = gridspec.GridSpec(4, 2, height_ratios=[1.2, 1.0, 0.9, 0.85], hspace=0.38, wspace=0.2)

    ax = fig.add_subplot(gs[0, :])
    ax.plot(g, e, lw=0.6, color="#4a86c5", alpha=0.5, label="frame difference (10 Hz)")
    ax.plot(g, np.convolve(e, np.ones(5) / 5, mode="same"), lw=1.6, color="#12355b",
            label="5-sample mean")
    for s, t_ in segs:
        ax.axvspan(s, t_, color="#f2c14e", alpha=0.15, lw=0)
    for f0, f1, _ in frz:
        ax.axvspan(f0, f1, color="#b23a48", alpha=0.55, lw=0)
    ax.axvspan(*HOLE, color="grey", alpha=0.18, lw=0)
    ax.text(np.mean(HOLE), 38, "capture hole\n(8.0-16.4 s)", ha="center", fontsize=8, color="#444")
    for m in mv:
        ax.annotate("", xy=(m["t0"], -2.6), xytext=(m["t0"], -0.2),
                    arrowprops=dict(arrowstyle="-|>", color="#e07a5f", lw=0.9))
    ax.set_ylim(-3.6, 41)
    ax.set_xlim(0, 83.4)
    ax.set_xlabel("time (s)")
    ax.set_ylabel("mean |Δframe| (0-255)")
    ax.set_title("REFERENCE X4xOSvcREyI — motion energy over 83.3 s\n"
                 "yellow = speech (VAD, reference audio) · red = literal freeze · orange = camera-move onset",
                 fontsize=12)
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(alpha=0.25)

    ax2 = fig.add_subplot(gs[1, 0])
    for row in stack[:12]:
        ax2.plot(uu, row, lw=0.7, color="#9bb7d4", alpha=0.75)
    ax2.plot(uu, prof, lw=2.8, color="#12355b", label="median (n=%d)" % cnt)
    ax2.set_ylim(0, 1.05)
    ax2.set_xlabel("u = (t - t_move_start) / duration")
    ax2.set_ylabel("speed / peak speed")
    ax2.set_title("A. Speed inside one camera move (median of %d moves)\nrise ~0.1-0.2 s, peak at ~%.0f%% of the move, then a slow decay"
                  % (cnt, 100 * np.median(pk)), fontsize=10)
    ax2.legend(fontsize=8, loc="upper right")
    ax2.grid(alpha=0.25)

    ax3 = fig.add_subplot(gs[1, 1])
    ax3.plot(uu, p2, lw=2.4, color="#12355b", label="model displacement")
    for q, val in ((0.2, np.median(p20)), (0.5, np.median(p50)), (0.8, np.median(p80))):
        ax3.plot([q], [val], "o", color="#e07a5f", ms=8)
        ax3.annotate("%d%% at u=%.0f%%" % (100 * val, 100 * q), (q, val),
                     textcoords="offset points", xytext=(8, -14), fontsize=9, color="#b23a48")
    ax3.plot([0, 1], [0, 1], ls=":", color="grey", label="linear")
    ax3.set_xlabel("u")
    ax3.set_ylabel("share of the move's displacement")
    ax3.set_title("B. Displacement build-up (ease-out, ~30%% done in the first 20%%)", fontsize=10)
    ax3.legend(fontsize=8)
    ax3.grid(alpha=0.25)

    ax4 = fig.add_subplot(gs[2, 0])
    ax4.hist([m["dur"] for m in mv], bins=np.arange(0.3, 1.35, 0.1),
             color="#4a86c5", edgecolor="white")
    ax4.set_xlabel("camera move duration (s)")
    ax4.set_ylabel("count")
    ax4.set_title("C. Move durations — median %.2f s (p25 %.2f / p75 %.2f)"
                  % (summary["move_dur_median"], summary["move_dur_p25"], summary["move_dur_p75"]),
                  fontsize=10)
    ax4.grid(alpha=0.25)

    ax5 = fig.add_subplot(gs[2, 1])
    ax5.hist(gaps, bins=np.arange(0, 7.0, 0.5), color="#81b29a", edgecolor="white")
    ax5.set_xlabel("still time between consecutive moves (s)")
    ax5.set_ylabel("count")
    ax5.set_title("D. Stillness between moves — median %.1f s; camera is moving only %.0f%% of the runtime"
                  % (summary["gap_median"], 100 * summary["motion_share"]), fontsize=10)
    ax5.grid(alpha=0.25)

    ax6 = fig.add_subplot(gs[3, :])
    try:
        import compare_ours
        go, sp, pan_, dz, hdo = compare_ours.our_speed()
        ax6.plot(g, e / e.max(), lw=1.2, color="#12355b", label="REFERENCE motion energy / max")
        ax6.plot(go, sp / sp.max(), lw=1.0, color="#b23a48", alpha=0.85,
                 label="OURS (gv2 PCHIP) screen speed / max")
        ax6.set_xlim(0, 83.4)
        ax6.set_ylim(0, 1.05)
        ax6.set_xlabel("time (s)")
        ax6.set_ylabel("normalised motion")
        ax6.set_title("E. Reference vs our current camera (same 83.3 s timeline, each normalised to its own peak)\n"
                      "reference = flat stills + recurrent 0.4-1.1 s bursts; ours = permanent drift (never a still frame)",
                      fontsize=10)
        ax6.legend(fontsize=8, loc="upper right")
        ax6.grid(alpha=0.25)
    except Exception as exc:
        ax6.text(0.5, 0.5, "ours unavailable: %s" % exc, ha="center")

    out = "/workspace/downloads/ref_camera_motion_analysis.png"
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    print("wrote", out)
    json.dump(summary, open("/workspace/work/ggt_v2/refcam/summary.json", "w"), indent=1)
    np.savez("/workspace/work/ggt_v2/refcam/profiles.npz", uu=uu, prof=prof, v2=v2, p2=p2, g=g, e=e)


if __name__ == "__main__":
    main()
