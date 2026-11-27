#!/usr/bin/env python3
"""france_brazil_border_lite — the 66 s FlipCut Lite cut of the France–Brazil story.

FlipCut Lite is one rule set, applied to a whole episode:

* **the camera never moves inside a cut.** Every beat is authored with two
  identical camera keys, so the only motion is the ink: a fill builds, a measure
  draws on, a route reveals. A cut is a cut.
* **at most two place names a cut**, set in Cinzel-Bold, no chips, no hatching,
  no city dots. Whatever else the line says, the caption says.
* **one caption line**, `caption_fixed`, on the y `gv2.CAPTION_Y` sets.
* **the singularity** — `cutout_straighten` peels the two measured borders off
  the map, straightens them and reads the 107 km difference.

The geometry is not re-drawn here: every polyline and every km comes from the
full episode's story (`../france_brazil_border/story_v2.json`), so the two cuts
of one story cannot disagree about a border.

    python3 make_story.py --vo      # Supertonic takes -> audio/lite_m1/
    python3 make_story.py --build   # takes -> story_v2.json + out/master_timeline.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "france_brazil_border" / "story_v2.json"
V2CORE = HERE.parents[2] / "v2core"
sys.path.insert(0, str(V2CORE))
sys.path.insert(0, str(HERE.parents[2]))

import gv2  # noqa: E402

W, H = 1080, 1920
CREAM = [255, 244, 220]

# ---------------------------------------------------------------- cut plan
# dur = the whole cut, voice + air. The take is fitted inside it with `lead`
# in front and at least `tail` after, so a cut never runs long on speech.
CUTS = [
    dict(id="c1_hook", dur=5.4, cam=(4.0, 46.9, 44.0),
         say="Which country shares the longest land border with France? Spain? Belgium? Brazil?",
         cap="France's longest border?"),
    dict(id="c2_spain", dur=8.2, cam=(0.3, 43.3, 15.0),
         say="Spain runs six hundred and twenty-three kilometres along the Pyrenees — the border everyone pictures. Belgium is three kilometres behind.",
         cap="Spain — 623 km"),
    dict(id="c3_turn", dur=6.0, cam=(-1.0, 47.0, 34.0),
         say="Eight neighbours, from Monaco's four kilometres to Spain's six hundred and twenty-three. None of them is the record.",
         cap="8 neighbours. Not one."),
    dict(id="c4_atlantic", dur=5.1, cam=(-33.0, 27.0, 175.0),
         say="Cross the whole Atlantic to the north coast of South America. It is the same country.",
         cap="Cross the Atlantic"),
    dict(id="c5_guiana", dur=6.6, cam=(-53.0, 4.2, 12.0),
         say="This is French Guiana: a French department since nineteen forty-six, and part of the European Union.",
         cap="French Guiana is France"),
    dict(id="c6_border", dur=7.2, cam=(-52.7, 3.3, 14.5),
         say="Its border with Brazil is seven hundred and thirty kilometres: the longest France has, and the shortest Brazil has.",
         cap="730 km — with Brazil"),
    dict(id="c7_river", dur=5.6, cam=(-52.2, 3.6, 8.0),
         say="Four hundred and twenty-seven of those kilometres run down the Oyapock river.",
         cap="427 km is river"),
    dict(id="c8_1900", dur=6.6, cam=(-52.2, 3.0, 15.0),
         say="France once claimed more of this coast. In nineteen hundred, a Swiss arbiter moved the line to the river.",
         cap="1900 — the line moved"),
    dict(id="c9_cutout", dur=7.4, cam=(-52.7, 3.3, 14.5),
         say="Peel both borders off the map, pull them straight, and read the gap: a hundred and seven kilometres.",
         cap="623 vs 730: 107 km"),
    dict(id="c10_payoff", dur=5.5, cam=(-53.0, 4.2, 12.0),
         say="So the longest land border France has is not with Spain or Germany. It is with Brazil.",
         cap="France's longest: Brazil"),
]

LEAD, TAIL, CAP_LEAD = 0.10, 0.07, 0.03
SPEED, VOICE = 1.18, "M1"

# ---------------------------------------------------------------- geometry
src = json.loads(SRC.read_text())
beats_src = {b["id"]: b for b in src["beats"]}


def ov_of(bid, kind, text=None):
    for o in beats_src[bid]["overlays"]:
        if o["kind"] != kind:
            continue
        if text is not None and o.get("text") != text:
            continue
        return dict(o)
    raise KeyError((bid, kind, text))


def simplify(pts, tol):
    """Ramer–Douglas–Peucker on a lon/lat polyline (degrees)."""
    if len(pts) < 3:
        return [list(map(float, p)) for p in pts]
    a, b = pts[0], pts[-1]
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    norm = (dx * dx + dy * dy) ** 0.5
    best, idx = -1.0, -1
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        d = abs(dy * px - dx * py + bx * ay - by * ax) / norm if norm > 1e-9 else \
            ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
        if d > best:
            best, idx = d, i
    if best <= tol:
        return [list(map(float, a)), list(map(float, b))]
    left = simplify(pts[:idx + 1], tol)
    right = simplify(pts[idx:], tol)
    return left[:-1] + right


def chaikin(pts, passes=2):
    out = [list(map(float, p)) for p in pts]
    for _ in range(passes):
        if len(out) < 3:
            return out
        new = [out[0]]
        for a, b in zip(out, out[1:]):
            new.append([0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]])
            new.append([0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]])
        new.append(out[-1])
        out = new
    return out


def stroke(pts, tol=0.006):
    return chaikin(simplify(pts, tol), 2)


def trim_tail(pts, k=10.0):
    """Drop a trailing vertex that jumps away from the drawn line.

    The 730 km polyline ends with a 97 px hop that reads as a stray spike once
    the shape is off the plate; the border itself is the continuous part.
    """
    if len(pts) < 6:
        return pts
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    med = sorted(segs)[len(segs) // 2]
    while len(pts) > 4 and segs and segs[-1] > k * max(1.0, med):
        pts = pts[:-1]
        segs = segs[:-1]
    return pts


def label(name, cam, lon, lat, fs=None, pos=None, region=None, a=0.0, b=1e3):
    ov = {"kind": "label", "text": name, "a": a, "b": b}
    if region:
        ov["region"] = region
    if fs is not None:
        ov["fs"] = fs
    if pos is not None:
        ov["pos"] = [round(pos[0], 4), round(pos[1], 4)]
        return ov
    x, y = cam(lon, lat)
    ov["pos"] = [round(min(0.88, max(0.12, x / W)), 4),
                 round(min(0.62, max(0.10, y / H)), 4)]
    return ov


def measure(bid, text, dur, reveal, tol):
    ov = dict(ov_of(bid, "measure", text))
    ov["pts"] = trim_tail(stroke(ov["pts"], tol))
    ov["col"] = list(CREAM)
    ov["a"], ov["b"], ov["reveal"] = 0.30, dur - 0.04, reveal
    ov.pop("caliper", None)
    return ov


def fills(dur, *items):
    """Fills live for their own cut only: a plate tint that outlived its beat
    would darken every later cut (the Amapá claim washing into the close)."""
    return [dict(region=r, col=c, a=a, b=round(dur - 0.04, 3), alpha=al, ease=e)
            for r, c, a, al, e in items]


def build_overlays(c, i):
    """Each cut's ink, authored against its own fixed camera."""
    cam = gv2.Cam(*c["cam"])
    d = c["dur"]
    cid = c["id"]
    if cid == "c1_hook":
        # the fill is already on at frame 0: the hook opens on the country, not
        # on an empty map that fills in under the first word
        return [label("France", cam, 2.0, 46.9, fs=1.0, region="France", b=d - 0.04)], \
            fills(d, ("France", "#F6E4BC", 0.0, 0.50, 0.55))
    if cid == "c2_spain":
        return [label("Spain", cam, -3.3, 41.0, fs=0.92, pos=(0.25, 0.585), b=d - 0.04),
                label("France", cam, 1.6, 44.6, fs=0.92, pos=(0.60, 0.415), b=d - 0.04),
                measure("b02_spain", "623 km", d, 1.25, 0.022)], \
            fills(d, ("Spain", "#D4B481", 0.06, 0.34, 0.55),
                  ("France", "#F2E6C8", 0.06, 0.20, 0.55))
    if cid == "c3_turn":
        # one country lit, nothing else: at hd 34 the neighbours' fills read as
        # white-edged blobs, and the sentence is about the one country anyway
        return [label("France", cam, 1.6, 47.0, fs=1.25, region="France", b=d - 0.04)], \
            fills(d, ("France", "#F6E4BC", 0.06, 0.46, 0.6))
    if cid == "c4_atlantic":
        route = dict(ov_of("b05_jump", "route"))
        for k in ("rider", "ride", "ride_speed", "thin", "glow", "style"):
            route.pop(k, None)
        route.update(a=0.10, b=d - 0.04, reveal=1.6, col=list(CREAM), w=0.0082,
                     casing=[8, 10, 9], dash=[26, 16], fine=True, glow=0)
        return [{"kind": "label", "text": "ATLANTIC", "pos": [0.5, 0.145],
                 "a": 0.35, "b": d - 0.04, "fs": 0.8}, route], \
            fills(d, ("France", "#EDE3C8", 0.06, 0.50, 0.6),
                  ("France|Guyane française", "#3A6BC4", 0.06, 0.58, 0.6))
    if cid == "c5_guiana":
        return [label("French Guiana", cam, -53.2, 4.35, fs=0.95,
                      region="France|Guyane française", b=d - 0.04),
                label("Brazil", cam, -51.4, 2.9, fs=0.85, pos=(0.68, 0.66), b=d - 0.04)], \
            fills(d, ("France|Guyane française", "#2E5AAC", 0.07, 0.46, 0.6))
    if cid == "c6_border":
        return [label("Brazil", cam, -51.45, 3.15, fs=0.85, pos=(0.70, 0.625), b=d - 0.04),
                measure("b08_730", "730 km", d, 1.30, 0.016)], \
            fills(d, ("France|Guyane française", "#2E5AAC", 0.06, 0.40, 0.6))
    if cid == "c7_river":
        return [label("Oyapock", cam, -51.95, 3.95, fs=0.82, pos=(0.235, 0.455), b=d - 0.04),
                measure("b09_river", "427 km", d, 1.30, 0.012)], \
            fills(d, ("France|Guyane française", "#2E5AAC", 0.06, 0.34, 0.6))
    if cid == "c8_1900":
        # the claim is not the same tint as France: gold reads as "what was
        # argued over" beside the blue that stayed
        return [label("Amapá", cam, -51.6, 1.5, fs=0.85, region="Brazil|Amapá", b=d - 0.04)], \
            fills(d, ("Brazil|Amapá", "#D9A356", 0.10, 0.30, 0.9),
                  ("France|Guyane française", "#2E5AAC", 0.06, 0.34, 0.5))
    if cid == "c9_cutout":
        return [], fills(d, ("France|Guyane française", "#2E5AAC", 0.0, 0.34, 0.6),
                         ("Brazil", "#C8A97A", 0.0, 0.10, 0.6))
    if cid == "c10_payoff":
        return [label("France", cam, -53.2, 4.35, fs=0.95,
                      region="France|Guyane française", b=d - 0.04),
                label("Brazil", cam, -51.4, 2.9, fs=0.85, pos=(0.68, 0.66), b=d - 0.04)], \
            fills(d, ("France|Guyane française", "#2E5AAC", 0.06, 0.50, 0.6))
    raise KeyError(cid)


# The board: two lines that earlier cuts measured, one scale, one comparison.
CUTOUT = {
    "x0": 0.135, "px_per_km": 1.08, "dim": [0.06, 0.85, 0.80],
    "diff": ["SPAIN", "BRAZIL"], "gap_label": "107 km", "ghost": True,
    "ribbons": [
        {"measure": ["c6_border", "730 km"], "km": 730, "name": "BRAZIL",
         "row": 0.495, "cam": [-52.7, 3.3, 14.5], "from_map": True,
         "fly": [0.10, 0.62], "pull": [0.66, 1.45], "lift": [0.02, 0.22],
         "label_t": 1.20, "number_fs": 58, "name_fs": 54},
        {"measure": ["c2_spain", "623 km"], "km": 623, "name": "SPAIN",
         "row": 0.325, "cam": [0.3, 43.3, 15.0], "from_map": False,
         "fly_from_px": [-320, 300], "fly": [1.45, 1.78], "pull": [1.78, 2.55],
         "label_t": 2.30, "lift": [0.0, 0.0], "number_fs": 58, "name_fs": 54},
    ],
}


def story_doc():
    beats = []
    for i, c in enumerate(CUTS):
        overlays, fl = build_overlays(c, i)
        b = {
            "id": c["id"],
            "role": "hook" if i == 0 else ("payoff" if i == len(CUTS) - 1 else "turn"),
            "say": c["say"],
            "clauses": [{"say": c["say"], "cap": c["cap"]}],
            # two identical keys: the cut holds its camera, and the next cut
            # opens on its own frame — a cut, never a move
            "cam": {"moves": [[0.0] + list(c["cam"]), [round(c["dur"] - 0.02, 2)] + list(c["cam"])]},
            "overlays": overlays,
            "plate": {"state": "sat", "fills": fl},
        }
        if c["id"] == "c9_cutout":
            b["cutout"] = CUTOUT
        beats.append(b)
    return {
        "id": "france_brazil_border_lite",
        "title": "France's longest land border is with Brazil — FlipCut Lite 64 s",
        "format": "lite-10cut-64s",
        "total_hint": round(sum(c["dur"] for c in CUTS), 2),
        "cam_range": "authored",
        "cam_drift": False,
        "cam_lock": True,
        "caption_fixed": True,
        "caption_fs": 60,
        "country_labels": False,
        # FlipCut Lite is authored, not directed: the compiler's passes add
        # headers, cover labels, chips and prop beats, which is exactly what
        # this format does not have. The story goes to the renderer as written.
        "autodirect": False,
        "subjects": ["France", "Brazil", "Spain", "France|Guyane française"],
        "projection": {"xs": 1.0},
        "grade": src["grade"],
        "cam_policy": {"long_hold_s": 6.0, "sub_gap_s": 3.0, "burst_max": 1.1,
                       "target_dv": 2.2},
        "basemap": src["basemap"],
        "beats": beats,
    }


# ---------------------------------------------------------------- timeline
def timeline_doc(takes):
    t0, rows = 0.0, []
    for i, c in enumerate(CUTS):
        d = c["dur"]
        speech = takes[i]["dur"]
        st = round(t0 + LEAD, 3)
        en = round(t0 + d - TAIL, 3)
        if st + speech > en:               # never let a take run past its cut
            raise SystemExit(f"{c['id']}: take {speech:.2f} s does not fit {d:.2f} s cut "
                             f"(room {en - st:.2f} s)")
        rows.append({
            "id": c["id"], "role": "hook" if i == 0 else ("payoff" if i == len(CUTS) - 1 else "turn"),
            "say": c["say"], "t0": round(t0, 3), "t1": round(t0 + d - 0.03, 3),
            "clauses": [{"i": 0, "say": c["say"], "cap": c["cap"],
                         "t0": round(t0 + CAP_LEAD, 3), "t1": en, "words": []}],
            "speech": [st, round(st + speech, 3)],
        })
        t0 += d
    total = round(sum(c["dur"] for c in CUTS), 2)
    words = sum(len(c["say"].split()) for c in CUTS)
    voice = assemble_voice(takes, rows, total)
    return {"total": total, "voice": str(voice), "voice_name": VOICE, "speed": SPEED, "gap_s": 0.0,
            "first_word_s": LEAD, "speech_s": round(sum(t["dur"] for t in takes), 3),
            "words": words, "wpm": round(60 * words / total, 1),
            "spoken_wpm": round(60 * words / sum(t["dur"] for t in takes), 1),
            "alignment": "authored", "beats": rows}


def assemble_voice(takes, rows, total):
    """The takes on their cut clocks as one 48 kHz mono track (the mix reads it)."""
    import numpy as np
    import soundfile as sf
    sr = 48000
    n = int(round(total * sr)) + sr // 2
    mix = np.zeros(n, dtype=np.float32)
    for t, row in zip(takes, rows):
        x, s_in = sf.read(t["wav"], dtype="float32")
        assert s_in == sr, (t["wav"], s_in)
        if x.ndim > 1:
            x = x.mean(1)
        i = int(round(row["speech"][0] * sr))
        j = min(n, i + len(x))
        mix[i:j] += x[: j - i]
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    dst = out / "voice.wav"
    sf.write(str(dst), mix, sr, subtype="PCM_24")
    return dst


def align_words(tl, voice):
    """Whisper word times for the assembled voice, mapped into the cut clauses.

    The cuts are authored, so the only thing the alignment can do is say *when*
    inside a cut each word is spoken — which is exactly what the pace and
    silence gates read, and what a caption never needs (one line per cut).
    """
    import audio_first
    words, dur = audio_first.whisper_words(Path(voice))
    by_beat = {row["id"]: [] for row in tl["beats"]}
    for row in tl["beats"]:
        a, b = row["speech"]
        seg = [w for w in words if a - 0.12 <= w["a"] <= b + 0.12]
        by_beat[row["id"]] = [{"w": w["w"], "a": round(w["a"], 3), "b": round(w["b"], 3)}
                              for w in seg]
        spoken = row["say"].split()
        if len(seg) != len(spoken):
            # Whisper spells "730" as one token; the written line has three.
            # Keep the written count and share the measured span between them,
            # so a rate gate counts the words the episode actually says.
            print(f"  align {row['id']}: {len(seg)} tokens for {len(spoken)} words — "
                  f"span shared")
            a0 = seg[0]["a"] if seg else row["speech"][0]
            a1 = seg[-1]["b"] if seg else row["speech"][1]
            n = len(spoken)
            seg = [{"w": w, "a": round(a0 + (a1 - a0) * i / n, 3),
                    "b": round(a0 + (a1 - a0) * (i + 1) / n, 3)}
                   for i, w in enumerate(spoken)]
        row["words"] = seg
        row["clauses"][0]["words"] = seg
    tl["alignment"] = "whisper"
    tl["voice_duration_s"] = round(dur, 3)
    return tl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vo", action="store_true", help="synthesise the takes")
    ap.add_argument("--build", action="store_true", help="write story + timeline")
    ap.add_argument("--align", action="store_true", help="Whisper word times into the timeline")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    takes_dir = HERE / "audio" / "lite_m1"
    if a.vo or not (takes_dir / "takes.json").is_file():
        import narrate_v2
        doc = narrate_v2.synth([c["say"] for c in CUTS], takes_dir, SPEED, VOICE, a.force)
        takes = doc["takes"]
        print("voiced", len(takes), "takes,", round(sum(t["dur"] for t in takes), 2), "s")
    takes = json.loads((takes_dir / "takes.json").read_text())["takes"]
    if a.vo and not a.build:
        for c, t in zip(CUTS, takes):
            print(f"  {c['id']:<12} take {t['dur']:5.2f} s  in {c['dur']:4.2f} s cut"
                  f"  room {c['dur'] - LEAD - TAIL - t['dur']:5.2f} s")
        return
    story = story_doc()
    tl = timeline_doc(takes)
    if a.align:
        tl = align_words(tl, (HERE / "out" / "voice.wav"))
    (HERE / "story_v2.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / "master_timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print("story", len(story["beats"]), "cuts", tl["total"], "s",
          tl["words"], "words", tl["wpm"], "wpm")
    for c, t in zip(CUTS, takes):
        print(f"  {c['id']:<12} {c['dur']:4.2f} s  take {t['dur']:5.2f} s")


if __name__ == "__main__":
    main()
