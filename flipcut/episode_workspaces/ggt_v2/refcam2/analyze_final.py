"""Assemble the cross-check numbers for all reference films (UK + 3 others)."""
from __future__ import annotations
import json, os
import numpy as np
import lib

ORDER = ["X4xOSvcREyI", "ulmKClgP85g", "iZS0b9U9UPs", "iaeYlPNeZio", "ZwZo-3ZLbA4"]
LABEL = {
    "X4xOSvcREyI": "UK (2026-11-12, 83s)",
    "ulmKClgP85g": "Darien Gap (2024-10-05, 60s)",
    "iZS0b9U9UPs": "Dingo Fence (2026-10-25, 62s)",
    "iaeYlPNeZio": "New Orleans (2026-10-22, 93s)",
    "ZwZo-3ZLbA4": "House vs Senate (2026-11-04, 114s)",
}


def series(vid):
    if vid == "X4xOSvcREyI":
        t, v = lib.uk_series()
    else:
        t, v = lib.load_video(vid)
    dur = lib.VIDEOS[vid]["dur"]
    g, e = lib.uniform(t, v, dur)
    return g, lib.medfilt(e, 3), dur


def analyse(vid):
    g, e, dur = series(vid)
    cuts = lib.find_cuts(e, g)
    cm = np.zeros(len(e), bool)
    for c in cuts:
        i = int(round(c["t"] / 0.1))
        cm[max(0, i - 1):i + 1] = True
    mv, base, thr = lib.find_moves(e, g, cut_mask=cm)
    recs, s = lib.move_stats(mv, e, g, dur)
    frz = lib.find_freezes(e, g)
    gaps = sorted([b["t0"] - a["t1"] for a, b in zip(mv[:-1], mv[1:])])
    prof = []
    for m in recs:
        p = lib.profile(e[m["i0"]:m["i1"]])
        if p is not None:
            prof.append(p)
    prof = np.median(np.array(prof), axis=0) if prof else None
    return dict(vid=vid, g=g, e=e, dur=dur, cuts=cuts, mv=recs, st=s, frz=frz,
                gap_p90=float(np.percentile(gaps, 90)) if gaps else None,
                prof=prof)


def mode_table(vid):
    path = os.path.join("modes_%s.json" % vid)
    if not os.path.exists(path):
        return []
    return json.load(open(path))


def main():
    out = {}
    for vid in ORDER:
        r = analyse(vid)
        out[vid] = dict(dur=r["dur"], n_moves=r["st"]["n_moves"],
                        per10=r["st"]["moves_per_10s"], share=r["st"]["motion_share"],
                        med=r["st"]["move_dur_median"], p25=r["st"]["move_dur_p25"],
                        p75=r["st"]["move_dur_p75"], mx=r["st"]["move_dur_max"],
                        p20=r["st"]["p20"], p50=r["st"]["p50"], p80=r["st"]["p80"],
                        peakf=r["st"]["peak_frac"], still=r["st"]["still_energy_median"],
                        dead=r["st"]["dead_share"], creep=r["st"]["creep_share"],
                        gap=r["st"]["gap_median"], gap90=r["gap_p90"],
                        ncuts=len(r["cuts"]), freezes=round(sum(f["dur"] for f in r["frz"]), 2),
                        durlist=[m["dur"] for m in r["mv"]])
        print("%-30s moves=%2d per10s=%.2f share=%.3f dur=%.2f(%.2f-%.2f) p20=%.2f p50=%.2f p80=%.2f still=%.2f dead=%.2f creep=%.2f cuts=%d freeze=%.1f"
              % (LABEL[vid], out[vid]["n_moves"], out[vid]["per10"], out[vid]["share"],
                 out[vid]["med"], out[vid]["p25"], out[vid]["p75"], out[vid]["p20"],
                 out[vid]["p50"], out[vid]["p80"], out[vid]["still"], out[vid]["dead"],
                 out[vid]["creep"], out[vid]["ncuts"], out[vid]["freezes"]))
    json.dump(out, open("compare.json", "w"), indent=1)


if __name__ == "__main__":
    main()
