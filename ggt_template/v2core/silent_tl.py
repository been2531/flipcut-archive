"""Hand-timed master timeline, for a machine with no Supertonic voice.

`ggt.py narrate` needs Supertonic and a Whisper pass. When those are not on
the box, a story can still be rendered: this writes `out/master_timeline.json`
from the clauses themselves. Each clause is spoken at `wpm` (default 176, the
GeoGlobeTales border-short pace), clamped so no clause runs past the 3.5 s
gate, with a short breath between clauses and a slightly longer one between
beats. Word times are spread evenly inside the clause — enough for the
caption, dwell and WPM gates, not a claim that a voice was aligned.

    python3 -m v2core.silent_tl episodes/v2/<slug>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _words(say):
    return [w for w in str(say or "").replace("—", " ").split() if w]


def build(story, wpm=176.0, gap=0.16, beat_gap=0.28, lead=0.05):
    """Return a master_timeline dict. Does not mutate `story`."""
    wpm = max(80.0, float(wpm))
    beats = []
    t = float(lead)
    first = None
    for b in story["beats"]:
        clauses = []
        bt0 = t
        for i, c in enumerate(b.get("clauses") or []):
            words = _words(c.get("say") or c.get("cap") or "")
            dur = max(0.9, min(3.45, len(words) * 60.0 / wpm))
            t1 = t + dur
            step = dur / max(1, len(words))
            ww = [{"w": w, "a": round(t + k * step, 3), "b": round(t + (k + 1) * step, 3)}
                  for k, w in enumerate(words)]
            if first is None and ww:
                first = ww[0]["a"]
            clauses.append({"i": i, "say": c.get("say") or "", "cap": c.get("cap") or "",
                            "t0": round(t, 3), "t1": round(t1, 3), "words": ww})
            t = t1 + (gap if i < len(b.get("clauses") or []) - 1 else 0.0)
        beats.append({"id": b["id"], "role": b.get("role") or "", "say": b.get("say") or "",
                      "t0": round(bt0, 3), "t1": round(t, 3), "clauses": clauses, "words": []})
        t += beat_gap
    total = round(t - beat_gap + 0.35, 3)
    nwords = sum(len(c["words"]) for b in beats for c in b["clauses"])
    spoken = max(0.1, total - lead)
    return {"total": total, "beats": beats,
            "alignment": {"method": "silent_tl", "wpm": wpm,
                          "note": "hand timings, no TTS — see v2core/silent_tl.py"},
            "wpm": round(nwords / spoken * 60.0, 1),
            "spoken_wpm": round(nwords / spoken * 60.0, 1),
            "first_word_s": first if first is not None else lead}


def write(ep: Path, story=None, **kw) -> Path:
    ep = Path(ep)
    story = story if story is not None else json.loads((ep / "story_v2.json").read_text())
    tl = build(story, **kw)
    out = ep / "out"
    out.mkdir(parents=True, exist_ok=True)
    p = out / "master_timeline.json"
    p.write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    return p


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv:
        print("usage: python3 -m v2core.silent_tl <episode-dir>")
        return 2
    p = write(Path(argv[0]))
    tl = json.loads(p.read_text())
    print(json.dumps({"timeline": str(p), "total": tl["total"], "wpm": tl["wpm"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
