"""Shared helpers for the reference-measure scripts (main 95d6b72d). Measurement only; no gate is changed."""
import json, os, re, sys
from pathlib import Path
import numpy as np

SRC = Path("/workspace/flipcut-ref-measure_src/flipcut/timelapse/ggt_learning")   # read-only checkout of origin/main 95d6b72d
MP4 = Path("/workspace/flipcut-ref-measure_tmp/mp4")                              # temporary, deleted after measuring
OUT = Path("/workspace/flipcut-ref-measure_out")
IDS = ["OwwIxhPXheI", "sBbMTPhw91U", "LCHCTQCA7YY", "DB7JrTfqbpE", "YYW8gmXmQyE",
       "_NwUL3-o-I8", "WrGEtN6Szm0", "mzgh3y1UpKE", "dVH_1ke1D1g", "8fhTMC5ORcI"]   # coggnize_catalog.json (10/10)
if os.environ.get("REF_IDS"):
    IDS = os.environ["REF_IDS"].split(",")

def pct(vals, label=None):
    v = [float(x) for x in vals if x is not None and not (isinstance(x, float) and np.isnan(x))]
    if not v:
        return {"n": 0}
    a = np.array(v)
    return {"n": len(v), "min": round(float(a.min()), 3), "p25": round(float(np.percentile(a, 25)), 3),
            "p50": round(float(np.percentile(a, 50)), 3), "p75": round(float(np.percentile(a, 75)), 3),
            "p90": round(float(np.percentile(a, 90)), 3), "max": round(float(a.max()), 3)}

def words(vid):
    """Caption words with absolute times from <id>.en.json3 (rolling captions de-duplicated, [bracketed] cues dropped)."""
    d = json.load(open(MP4 / f"{vid}.en.json3"))
    out = []
    for e in d["events"]:
        t0 = e.get("tStartMs", 0)
        for s in e.get("segs", []) or []:
            w = (s.get("utf8") or "").strip()
            if not w or w.startswith("["):
                continue
            out.append([(t0 + (s.get("tOffsetMs") or 0)) / 1000.0, w])
    out.sort()
    ded = []
    for t, w in out:
        if ded and ded[-1][1] == w and abs(ded[-1][0] - t) < 0.15:
            continue
        ded.append([t, w])
    return ded

def sentences(vid, clause=False, min_s=1.5, max_s=6.0):
    """Segments = sentences (terminal . ? !), optionally clauses (also , ;). Segments shorter than min_s merge forward."""
    ws = words(vid)
    if not ws:
        return []
    pat = re.compile(r"[.?!,;:]$" if clause else r"[.?!]$")
    segs, cur = [], []
    for i, (t, w) in enumerate(ws):
        cur.append((t, w))
        if pat.search(w):
            segs.append(cur); cur = []
    if cur:
        segs.append(cur)
    # captions without punctuation give one huge "sentence": split any piece longer than max_s at its largest word gaps
    def split(seg):
        t0 = seg[0][0]; t1 = seg[-1][0] + 0.6
        if t1 - t0 <= max_s or len(seg) < 4:
            return [seg]
        gaps = [(seg[k + 1][0] - seg[k][0], k) for k in range(1, len(seg) - 2)
                if seg[k][0] - t0 >= 1.5 and t1 - seg[k + 1][0] >= 1.5]
        if not gaps:
            return [seg]
        # split at the biggest gap nearest the middle half (ties -> larger gap)
        mid = (t0 + t1) / 2
        g, k = max(gaps, key=lambda x: (round(x[0], 2), -abs(seg[x[1] + 1][0] - mid)))
        return split(seg[:k + 1]) + split(seg[k + 1:])
    segs = [piece for sg in segs for piece in split(sg)]
    out = []
    for i, s in enumerate(segs):
        t0 = s[0][0]
        nxt = segs[i + 1][0][0] if i + 1 < len(segs) else None
        t1 = nxt if nxt is not None else s[-1][0] + 0.6
        out.append({"t0": t0, "t1": t1, "text": " ".join(w for _, w in s)})
    merged = []
    for s in out:
        if merged and (merged[-1]["t1"] - merged[-1]["t0"]) < min_s:
            merged[-1]["t1"] = s["t1"]; merged[-1]["text"] += " " + s["text"]
        else:
            merged.append(dict(s))
    if len(merged) > 1 and (merged[-1]["t1"] - merged[-1]["t0"]) < min_s:
        a = merged.pop(); merged[-1]["t1"] = a["t1"]; merged[-1]["text"] += " " + a["text"]
    for i, s in enumerate(merged):
        s["beat"] = f"seg{i+1}"
    return merged
