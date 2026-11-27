"""Comparison chart: reference camera grammar across 5 GeoGlobeTales shorts."""
from __future__ import annotations
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import gridspec
import lib
from analyze_final import analyse, ORDER, LABEL

COLORS = {
    "X4xOSvcREyI": "#12355b",
    "ulmKClgP85g": "#b23a48",
    "iZS0b9U9UPs": "#2a9d8f",
    "iaeYlPNeZio": "#e07a5f",
    "ZwZo-3ZLbA4": "#7b6d8d",
}
SHORT = {
    "X4xOSvcREyI": "UK (83 s)",
    "ulmKClgP85g": "Darien Gap (60 s)",
    "iZS0b9U9UPs": "Dingo Fence (62 s)",
    "iaeYlPNeZio": "New Orleans (93 s)",
    "ZwZo-3ZLbA4": "House vs Senate (114 s)",
}


def modes_of(vid):
    p = "modes_%s.json" % vid
    if not os.path.exists(p):
        return []
    return json.load(open(p))


def classify(row, dur_of_label):
    label, n = row[0], row[1]
    if len(row) < 9:
        return "short"
    px, py, k, rr = row[2], row[3], row[4], row[5]
    pan = float(np.hypot(px, py))
    if label[0] == "h":
        return "hold"
    if pan >= 0.30:
        return "pan/long"
    if rr <= 0.90:
        return "zoom-out"
    if rr >= 1.10:
        return "zoom-in"
    return "re-frame"


def main():
    data = {vid: analyse(vid) for vid in ORDER}
    fig = plt.figure(figsize=(17, 23), dpi=110)
    gs = gridspec.GridSpec(6, 2, height_ratios=[2.5, 1.0, 1.15, 0.95, 1.1, 0.95],
                           hspace=0.55, wspace=0.22)

    # ---------- A: energy traces ----------
    axA = fig.add_subplot(gs[0, :])
    n = len(ORDER)
    off = 0.0
    yticks, ylabels = [], []
    for vid in ORDER:
        d = data[vid]
        g, e = d["g"], d["e"]
        axA.plot(g, np.minimum(e, 33) + off, lw=0.7, color=COLORS[vid], alpha=0.85)
        for m in d["mv"]:
            axA.plot([m["t0"], m["t0"]], [off - 1.6, off - 0.2], lw=0.8, color=COLORS[vid], alpha=0.8)
        for c in d["cuts"]:
            axA.axvline(c["t"], ymin=0, ymax=1, color="k", lw=0.6, ls=(0, (2, 3)), alpha=0.25)
        for f in d["frz"]:
            if f["dur"] >= 0.3:
                axA.plot([f["t0"], f["t1"]], [off + 0.3, off + 0.3], lw=3.2, color="#f2c14e", solid_capstyle="butt")
        yticks.append(off + 10)
        ylabels.append(SHORT[vid])
        off += 46
    axA.set_yticks(yticks)
    axA.set_yticklabels(ylabels, fontsize=9)
    axA.set_xlabel("time in the reference video (s)")
    axA.set_ylabel("mean |Δframe| per 0.1 s (0-255), rows offset by 46")
    axA.set_xlim(0, 115)
    axA.set_ylim(-4, off + 4)
    axA.grid(alpha=0.2, axis="x")
    axA.set_title("A. Motion energy of five GeoGlobeTales references, measured the same way (10 Hz browser playback, 96×170 frame difference)\n"
                  "teal ticks = camera-move onset · yellow bar = literal freeze (Δ=0) · dashed vertical = editorial hard cut",
                  fontsize=11)

    # ---------- B: move durations ----------
    axB = fig.add_subplot(gs[1, 0])
    durs = [[m["dur"] for m in data[v]["mv"]] for v in ORDER]
    bp = axB.boxplot(durs, vert=True, widths=0.55, patch_artist=True, showfliers=False,
                     medianprops=dict(color="k", lw=1.4))
    for patch, vid in zip(bp["boxes"], ORDER):
        patch.set_facecolor(COLORS[vid]); patch.set_alpha(0.55)
    axB.set_xticklabels([SHORT[v].split(" (")[0] for v in ORDER], rotation=18, ha="right", fontsize=8)
    axB.set_ylabel("camera-move duration (s)")
    axB.set_title("B. How long one move lasts — median 0.6–0.8 s in every film", fontsize=10)
    axB.grid(alpha=0.2, axis="y")

    # ---------- C: internal speed profile ----------
    axC = fig.add_subplot(gs[1, 1])
    for vid in ORDER:
        p = data[vid]["prof"]
        if p is not None:
            axC.plot(np.linspace(0, 1, len(p)), p / p.max(), lw=1.8, color=COLORS[vid],
                     label=SHORT[vid].split(" (")[0])
    stack = []
    for vid in ORDER:
        p = data[vid]["prof"]
        if p is not None:
            stack.append(p / p.max())
    med = np.median(np.array(stack), axis=0)
    axC.plot(np.linspace(0, 1, len(med)), med, lw=2.6, color="k", alpha=0.75,
             label="median of the five films")
    axC.set_xlabel("u = elapsed / move duration")
    axC.set_ylabel("speed / peak speed")
    axC.set_title("C. Inside one move: the same ease-out snap, peak at u≈0.25", fontsize=10)
    axC.legend(fontsize=7, loc="lower left")
    axC.grid(alpha=0.2)
    axC.set_ylim(0, 1.05)

    # ---------- D: displacement build-up ----------
    axD = fig.add_subplot(gs[2, 0])
    xs = np.arange(len(ORDER))
    w = 0.26
    p20 = [data[v]["st"]["p20"] for v in ORDER]
    p50 = [data[v]["st"]["p50"] for v in ORDER]
    p80 = [data[v]["st"]["p80"] for v in ORDER]
    axD.bar(xs - w, p20, w, label="u=0.2", color="#8ab17d")
    axD.bar(xs, p50, w, label="u=0.5", color="#4a86c5")
    axD.bar(xs + w, p80, w, label="u=0.8", color="#12355b")
    axD.axhline(1.0, color="k", lw=0.6)
    axD.set_xticks(xs)
    axD.set_xticklabels([SHORT[v].split(" (")[0] for v in ORDER], rotation=18, ha="right", fontsize=8)
    axD.set_ylabel("share of the move's displacement")
    axD.set_title("D. Displacement already done at 20/50/80 % of the move\n(UK 0.32/0.60/0.88 — every film within ±0.05)", fontsize=10)
    axD.legend(fontsize=8)
    axD.grid(alpha=0.2, axis="y")

    # ---------- E: hold behaviour ----------
    axE = fig.add_subplot(gs[2, 1])
    dead = [data[v]["st"]["dead_share"] for v in ORDER]
    creep = [data[v]["st"]["creep_share"] for v in ORDER]
    active = [1 - a - b for a, b in zip(dead, creep)]
    axE.bar(xs, dead, 0.6, label="Δ<0.3 : frozen", color="#b23a48")
    axE.bar(xs, creep, 0.6, bottom=dead, label="0.3≤Δ<3 : slow creep", color="#f2c14e")
    axE.bar(xs, active, 0.6, bottom=[a + b for a, b in zip(dead, creep)],
            label="Δ≥3 : real motion (includes overlay animation)", color="#4a86c5")
    for i, v in enumerate(ORDER):
        axE.text(i, 1.03, "freeze %.1fs" % sum(f["dur"] for f in data[v]["frz"]) if True else "", ha="center", fontsize=7)
    axE.set_xticks(xs)
    axE.set_xticklabels([SHORT[v].split(" (")[0] for v in ORDER], rotation=18, ha="right", fontsize=8)
    axE.set_ylabel("share of the hold samples")
    axE.set_ylim(0, 1.15)
    axE.set_title("E. What happens between moves — slow creep is the rule,\nfrozen frames are the exception", fontsize=10)
    axE.legend(fontsize=7, loc="lower right")
    axE.grid(alpha=0.2, axis="y")

    # ---------- F: pan per move ----------
    axF = fig.add_subplot(gs[3, :])
    for vid in ORDER:
        rows = [r for r in modes_of(vid) if r[0][0] == "m"]
        if not rows:
            continue
        x = [np.hypot(r[2], r[3]) for r in rows]
        y = [data[vid]["mv"][int(r[0][1:])]["dur"] if int(r[0][1:]) < len(data[vid]["mv"]) else np.nan
             for r in rows]
        z = [r[4] for r in rows]
        sc = axF.scatter(x, y, s=46, c=[COLORS[vid]] * len(x), alpha=0.85, edgecolor="white", lw=0.5,
                         label=SHORT[vid].split(" (")[0])
    axF.axvline(0.12, color="grey", ls="--", lw=0.9)
    axF.axvline(0.30, color="grey", ls=":", lw=0.9)
    axF.text(0.32, 0.25, "pan ≥0.30 W = A→B travel", fontsize=7, color="grey")
    axF.set_xlabel("total pan inside the move (frame widths) — from frame-to-frame translation fit")
    axF.set_ylabel("move duration (s)")
    axF.set_title("F. Pan distance per move: most moves are 're-frame', only a few are long A→B travels", fontsize=10)
    axF.legend(fontsize=8, loc="upper right")
    axF.grid(alpha=0.2)

    # ---------- G: mode composition ----------
    axG = fig.add_subplot(gs[4, :])
    cats = ["re-frame", "zoom-in", "zoom-out", "pan/long"]
    bottoms = np.zeros(len(ORDER))
    cmap = {"re-frame": "#4a86c5", "zoom-in": "#2a9d8f", "zoom-out": "#e07a5f", "pan/long": "#b23a48"}
    for cat in cats:
        vals = []
        for vid in ORDER:
            rows = [r for r in modes_of(vid) if r[0][0] == "m"]
            vals.append(sum(1 for r in rows if classify(r, None) == cat))
        axG.barh(xs, vals, left=bottoms, color=cmap[cat], label=cat)
        bottoms += np.array(vals, dtype=float)
    axG.set_yticks(xs)
    axG.set_yticklabels([SHORT[v] for v in ORDER], fontsize=9)
    axG.invert_yaxis()
    axG.set_xlabel("number of camera moves")
    axG.set_title("G. Move-mode composition by directorial intent (heuristic from pan distance + zoom direction + duration)", fontsize=10)
    axG.legend(fontsize=8)
    axG.grid(alpha=0.2, axis="x")

    # ---------- H: summary text ----------
    axH = fig.add_subplot(gs[5, :])
    axH.axis("off")
    lines = ["%s : moves %d (%.1f per 10 s) · moving %.0f%% of runtime · median %.2f s · still Δ=%.1f · cuts %d · freeze %.1f s"
             % (SHORT[v], data[v]["st"]["n_moves"], data[v]["st"]["moves_per_10s"],
                100 * data[v]["st"]["motion_share"], data[v]["st"]["move_dur_median"],
                data[v]["st"]["still_energy_median"], len(data[v]["cuts"]),
                sum(f["dur"] for f in data[v]["frz"])) for v in ORDER]
    axH.text(0.01, 0.95, "\n".join(lines), va="top", fontsize=9, family="monospace")
    axH.set_title("H. Numbers behind the panels", fontsize=10, loc="left")

    out = "/workspace/downloads/ref_camera_crosscheck.png"
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    print("wrote", out)


if __name__ == "__main__":
    main()
