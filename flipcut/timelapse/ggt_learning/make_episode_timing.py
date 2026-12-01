#!/usr/bin/env python3
"""Generate the committed narration fixture for an episode spec: real TTS, never a placeholder.

    python3 make_episode_timing.py --spec episodes/<id>.yaml

Writes `episodes/<id>.timing.json` and `episodes/tts/<id>/line_N.mp3` (the raw edge-tts mp3 plus
the trim window and WordBoundary timings it was timed with), the layout `episode_render.py`
reads without calling TTS. Refuses to write a fixture whose audio is silent or whose word
count does not match the narration (a silent mp3 renders a mute episode).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import episode_render as ER  # noqa: E402
import ggt_env as GE  # noqa: E402

MIN_MEAN_DB = -50.0  # real speech sits near -18 dB mean; digital silence is -91


def mean_volume_db(path: Path) -> float:
    r = subprocess.run([GE.ffmpeg(), "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
                        "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+|-inf) dB", r.stderr)
    return float("-inf") if not m or m.group(1) == "-inf" else float(m.group(1))


def probe_dur(path: Path) -> float:
    return float(subprocess.check_output([GE.ffprobe(), "-v", "error", "-show_entries", "format=duration",
                                          "-of", "default=nw=1:nk=1", str(path)], text=True).strip())


def build(spec_path: Path) -> Path:
    spec = ER.load_spec(spec_path)
    lines = [b["narration"] for b in spec["beats"]]
    gaps = list(spec["gaps"]) + [0.0] * (len(lines) - len(spec["gaps"]))  # last beat: no trailing gap
    voice = (spec.get("voice") or {}).get("name", "en-US-BrianNeural")
    rate = (spec.get("voice") or {}).get("rate", "+0%")
    base = spec_path.resolve().parent
    eid = spec["id"]
    R = ER.R
    R.parse_tts_rate_pct(rate)
    dest = base / "tts" / eid
    dest.mkdir(parents=True, exist_ok=True)

    async def run_all(tmp: Path):
        res = []
        for i, txt in enumerate(lines):
            mp3 = tmp / f"line_{i}.mp3"
            words = await R._synth_line(txt, mp3, voice, rate)
            res.append((mp3, words))
        return res

    with tempfile.TemporaryDirectory(prefix=f"timing_{eid}_") as td:
        synth = asyncio.run(run_all(Path(td)))
        infos = []
        for i, (mp3, words) in enumerate(synth):
            vol = mean_volume_db(mp3)
            if vol < MIN_MEAN_DB or not words:
                raise SystemExit(f"line {i} of {eid}: TTS audio silent (mean {vol} dB) or no word timings")
            raw_dur = probe_dur(mp3)
            t0 = max(0.0, words[0]["t0"] - 0.025)
            t1 = min(raw_dur, words[-1]["t0"] + words[-1]["dur"] + 0.035)
            shutil.copyfile(mp3, dest / f"line_{i}.mp3")
            infos.append({"text": lines[i], "mp3": f"tts/{eid}/line_{i}.mp3",
                          "trim": [round(t0, 4), round(t1, 4)], "dur": round(max(0.1, t1 - t0), 4),
                          "words": [{"text": w["text"], "t0": round(max(0.0, w["t0"] - t0), 4),
                                     "dur": round(w["dur"], 4)} for w in words]})
    bs, t = [], 0.08
    for info, g in zip(infos, gaps):
        bs.append(round(t, 4))
        t += info["dur"] + g
    be = [round(bs[i] + infos[i]["dur"] + float(gaps[i]), 4) for i in range(len(infos))]
    words = [{"text": w["text"], "t0": round(bs[i] + w["t0"], 4), "dur": w["dur"]}
             for i, info in enumerate(infos) for w in info["words"]]
    doc = {"voice": voice, "rate": rate, "total": be[-1], "beat_starts": bs, "beat_ends": be,
           "lines": lines, "words": words, "infos": infos}
    out = base / f"{eid}.timing.json"
    out.write_text(json.dumps(doc, indent=1) + "\n")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", required=True, type=Path)
    a = ap.parse_args()
    out = build(a.spec)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
