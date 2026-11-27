#!/usr/bin/env python3
"""Shared clock for the Bible 5 Empires v3.1 film (picture + audio read this).

Eight cuts (표지 + 7 제국). Cut length = lead-in + the line's own measured speech
+ breathing room. `y=1700` rail is gone in v3.1, so nothing here feeds a rail.

  python3 bible3_plan.py          # print the clock
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TTS = json.loads((HERE / "out_bible_video" / "tts3.json").read_text())

FPS = 30

# The service's WordBoundary clock runs ~55 ms ahead of what the decoded MP3
# actually plays (24 kHz frame padding + attack); measured on all seven v2 lines.
WORD_DELAY = 0.055

# cut tag → (lead-in, tail, arrival offset or None, spoken words per display token)
SPEC = [
    ("01", 0.45, 1.05, None, [1, 1, 1, 1, 2, 1]),     # "1,500" <- fifteen hundred
    ("02", 0.40, 1.45, 1.15, None),
    ("03", 0.40, 1.45, None, None),
    ("04", 0.40, 1.45, 1.20, None),
    ("05", 0.40, 1.45, 1.10, None),
    ("06", 0.40, 1.45, 1.15, None),
    ("07", 0.40, 1.45, 1.00, None),
    ("08", 0.40, 1.45, 0.95, None),
]

# v3.1 transition: the previous empire's wash stays under the next cut for 0.4 s
TRANS_D = 0.40
COVER_PULSE = 0.90          # 4 ring pulse, 0 -> 1
COVER_BORDER = 0.60         # 5-empire border glow, radial wipe


def build(sub_tokens):
    """sub_tokens: BC.CUTS[i]['sub'] — [(display, gold), …] straight from v3.1."""
    cuts, t = [], 0.0
    for i, (tag, lead, tail, arr, groups) in enumerate(SPEC):
        rec = TTS[i]
        dur = round(max(3.0, lead + rec["speech_end"] + tail), 4)
        groups = groups or [1] * len(sub_tokens[i])
        if sum(groups) != len(rec["words"]):
            raise SystemExit(f"cut {tag}: tokens cover {sum(groups)} of {len(rec['words'])} words")
        c = dict(tag=tag, i=i, t0=round(t, 4), dur=dur, t1=round(t + dur, 4),
                 lead=lead, line_t0=round(t + lead, 4),
                 speech_end=round(t + lead + rec["speech_end"], 4),
                 text=rec["text"], words=rec["words"])
        c["arr_t"] = None if arr is None else round(t + arr, 4)
        k, toks = 0, []
        for (disp, emph), n in zip(sub_tokens[i], groups):
            w0 = rec["words"][k]
            w1 = rec["words"][min(k + n, len(rec["words"])) - 1]
            toks.append(dict(disp=disp, emph=emph, n=n,
                             t0=round(c["line_t0"] + w0["t"] + WORD_DELAY, 4),
                             t1=round(c["line_t0"] + w1["t"] + w1["d"] + WORD_DELAY, 4),
                             spoken=[w["text"] for w in rec["words"][k:k + n]]))
            k += n
        c["tokens"] = toks
        c["sub"] = [(d, e) for d, e in sub_tokens[i]]
        cuts.append(c)
        t += dur
    total = round(t, 4)
    trans = [dict(t0=cuts[i]["t0"], t1=round(cuts[i]["t0"] + TRANS_D, 4),
                  prev=cuts[i - 1]["tag"], tag=cuts[i]["tag"]) for i in range(1, len(cuts))]
    return dict(cuts=cuts, total=total, nframes=int(round(total * FPS)), fps=FPS,
                trans=trans, cover_pulse=COVER_PULSE, cover_border=COVER_BORDER)


def cut_at(cuts, t):
    for c in cuts:
        if c["t0"] <= t < c["t1"]:
            return c
    return cuts[-1]


def trans_at(plan, t):
    for z in plan["trans"]:
        if z["t0"] <= t < z["t1"]:
            return z
    return None


def report(plan):
    print(f"total {plan['total']}s  {plan['nframes']} frames @ {plan['fps']}fps")
    for c in plan["cuts"]:
        print(f"{c['tag']} {c['t0']:6.2f}-{c['t1']:6.2f} ({c['dur']:.2f}s) voice {c['line_t0']:6.2f} "
              f"speech_end {c['speech_end']:6.2f} arr {c['arr_t']}")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(HERE))
    import bible3_civ as BC
    report(build([c["sub"] for c in BC.CUTS]))
