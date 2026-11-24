#!/usr/bin/env python3
"""Narration + timeline for one week episode.

Order matters: the six lines are spoken first, then the cut windows are built
from what they actually take (lead 0.55 s, tail 0.50 s), so a line can never
spill into a transition. The resulting timeline is what the renderer reads —
transitions stay wordless (the year counts up there), exactly as in the
reviewed prototype.

    python3 audio_week.py g1        # run/g1.json + audio/g1/mix.wav + report
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
ARCHIVE = Path("/workspace/flipcut-archive/ggt_template")
sys.path.insert(0, str(ARCHIVE))
sys.path.insert(0, str(HERE))

import modules.narrate as N  # noqa: E402
from episodes import EPISODES  # noqa: E402
import anim_audio as AA  # noqa: E402  (paper_hit / finalize / measure)

# this box ships ffmpeg under /workspace/bin, not on PATH; the bank shells out by name
import os  # noqa: E402
os.environ["PATH"] = "/workspace/bin:" + os.environ.get("PATH", "")
N._duration = lambda p: float(sf.info(str(p)).duration)

SR = N.SR
LEAD, TAIL, MIN_ACT = 0.55, 0.50, 5.20
WASH = dict(p_max=1.62, band=0.55)
WASH2 = dict(p_max=1.52, band=0.50)


def trans_kind(k):
    return "cut" if k == "none" else k


def trans_len(kind):
    return 2.6 if kind == "cut" else 3.0


def build_timeline(key, durs):
    ep = EPISODES[key]
    cuts = ep["cuts"]
    acts, trans = [], []
    t = 0.0
    for i, cut in enumerate(cuts):
        dur = round(max(MIN_ACT, durs[i] + LEAD + TAIL), 2)
        acts.append(dict(i=i, year=cut["year"], sub=cut.get("sub"),
                         kicker=cut["kicker"], cap=cut["cap"], src=cut["src"],
                         t0=round(t, 2), t1=round(t + dur, 2)))
        t += dur
        if i < len(cuts) - 1:
            kind = trans_kind(ep["trans"][i + 1])
            ln = trans_len(kind)
            tr = dict(t0=round(t, 2), t1=round(t + ln, 2), a=i, b=i + 1, kind=kind,
                      a_year=cuts[i]["year"], b_year=cuts[i + 1]["year"])
            tr.update(WASH2 if kind == "twofront" else WASH)
            trans.append(tr)
            t += ln
    return dict(key=key, title=ep["title"], file=ep["file"], total=round(t, 2),
                acts=acts, trans=trans, lines=[c["line"] for c in cuts], durs=durs)


def label_events(run):
    meta = json.loads((HERE / "states" / run["key"] / "meta.json").read_text())
    ev, seen = [], set()
    for i, act in enumerate(run["acts"]):
        for lab in meta["cuts"][i]["labels"]:
            if lab["name"] in seen:
                continue
            seen.add(lab["name"])
            ev.append((act["t0"] + 0.30, "label", -28.0))
    return ev


def norm_loudness(mix, target=-14.5, iters=3):
    """Integrated-loudness normalisation with process-unique temp files.

    modules.narrate.loudness_to() writes /tmp/ggt_mix_meas.wav and
    /tmp/ggt_mix_ln.wav by fixed name, so two episodes mixing at once clobber
    each other; this does the same measurement in its own temp dir.
    """
    import re
    import subprocess
    import tempfile
    tmpdir = Path(tempfile.mkdtemp(prefix="week_ln_"))
    tmp = tmpdir / "m.wav"
    info = {}
    g = 0.0
    for _ in range(iters):
        out = mix * (10 ** (g / 20))
        pk = float(np.max(np.abs(out))) + 1e-12
        if pk > 0.95:
            out = out * (0.95 / pk)
        sf.write(str(tmp), np.stack([out, out], 1), SR)
        r = subprocess.run(["/workspace/bin/ffmpeg", "-nostats", "-i", str(tmp),
                            "-af", "ebur128=peak=true", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
        tp = re.findall(r"True peak:\s+(-?[\d.]+) dBTP", r)
        TP = float(tp[-1]) if tp else None
        info = dict(I=I, TP=TP, gain_db=round(g, 2))
        if abs(I - target) <= 0.15:
            break
        g += target - I
    return mix * (10 ** (g / 20)), info


def main(key):
    ep = EPISODES[key]
    out = HERE / "audio" / key
    out.mkdir(parents=True, exist_ok=True)
    lines = [c["line"] for c in ep["cuts"]]

    # 1. speak first (cached per sentence, so a rerun is cheap)
    tmp = N.synthesize_lines(lines, out, starts=None, total=None)
    durs = [round(s["b"] - s["a"], 3) for s in tmp["sentences"]]
    print(key, "line durs", durs, "sum", round(sum(durs), 2))

    # 2. windows from the voice
    run = build_timeline(key, durs)
    (HERE / "run").mkdir(exist_ok=True)
    (HERE / "run" / f"{key}.json").write_text(json.dumps(run, indent=1, ensure_ascii=False))
    print(key, "total", run["total"], "s")

    # 3. voice on the authored timeline
    starts = [a["t0"] + LEAD for a in run["acts"]]
    data = N.synthesize_lines(lines, out, starts=starts, total=run["total"])
    voice, sr = sf.read(data["voice"])
    if voice.ndim > 1:
        voice = voice.mean(1)
    voice = np.asarray(voice, dtype=np.float64)

    events = [(tr["t0"], "fill", -25.0) for tr in run["trans"]] + label_events(run)
    mix, minfo = N.mix_voice(voice, events, bed_rel_db=-22.0)

    # paper hits: one soft fold as each era lands
    act = np.abs(voice) > 1e-3
    vr = float(np.sqrt(np.mean(voice[act] ** 2))) if act.any() else 0.05
    for i, a in enumerate(run["acts"]):
        x = AA.paper_hit(seed=31 + i)
        x = x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * vr * 10 ** (-24.0 / 20)
        s = int(a["t0"] * SR)
        mix[s:s + len(x)] += x[: max(0, len(mix) - s)]

    mix, lufs = norm_loudness(mix, -14.5)
    mix, I, tp = AA.finalize(mix, out / "mix.wav", -14.5)
    pk = float(np.max(np.abs(mix)))
    if pk > 0.89:
        mix = np.tanh(mix / 0.89) * 0.89
        mix, I, tp = AA.finalize(mix, out / "mix.wav", -14.5, tol=0.35)
    N.write_mix(mix, out / "mix.wav")
    rep = N.audio_report(mix, voice, words=sum(len(l.split()) for l in lines))
    rep.update(lufs=dict(lufs, final_I=I, final_TP=tp), mix=minfo, lines=lines,
               starts=[round(s, 2) for s in starts], durs=durs,
               total_s=round(len(mix) / SR, 2))
    (out / "report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(key, "audio", rep["total_s"], "s  I", I, "TP", tp, "speech", data["speech_s"])
    return run


if __name__ == "__main__":
    for k in (sys.argv[1:] or ["g1"]):
        main(k)
