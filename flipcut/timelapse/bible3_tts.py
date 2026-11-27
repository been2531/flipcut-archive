#!/usr/bin/env python3
"""Step 1 of the Bible 5 Empires v3.1 film: 8-line Brian narration + WordBoundary clock.

The v2 film already has six approved lines (out_bible_video/line01..06.mp3 with
their word clock in tts.json). v3.1 has eight cuts, so only the two new lines are
synthesized here — the approved six are reused byte for byte, so their measured
prosody and timing do not change.

  python3 bible3_tts.py            # writes out_out_bible_video/tts3.json

New lines (v3.1):
  07  Then came Alexander.      (CUT 07 마케도니아)
  08  And Rome took it all.     (CUT 08 로마)
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out_bible_video"
OUT.mkdir(exist_ok=True)

VOICE = "en-US-BrianNeural"
RATE = "+0%"

# (file stem, text or None when the v2 take is reused)
LINES = [
    ("line01", None),
    ("line02", None),
    ("line03", None),
    ("line04", None),
    ("line05", None),
    ("line06", None),
    ("line07_alexander", "Then came Alexander."),
    ("line08_rome", "And Rome took it all."),
]


async def synth(text, mp3):
    import edge_tts
    c = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
    audio = bytearray()
    words = []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append(dict(text=ch["text"],
                              t=round(ch["offset"] / 1e7, 4),
                              d=round(ch["duration"] / 1e7, 4)))
    mp3.write_bytes(bytes(audio))
    return words


def main():
    old = {r["idx"]: r for r in json.loads((OUT / "tts.json").read_text())}
    doc = []
    for i, (stem, text) in enumerate(LINES, start=1):
        mp3 = OUT / f"{stem}.mp3"
        if text is None:
            rec = dict(old[i])
            rec["mp3"] = str(mp3)
            if Path(rec["mp3"]).exists() is False:
                raise SystemExit(f"missing reused take {rec['mp3']}")
        else:
            if not mp3.exists():
                words = asyncio.run(synth(text, mp3))
            else:                                        # re-derive the clock from the take
                words = asyncio.run(synth(text, mp3))
            end = max((w["t"] + w["d"]) for w in words) if words else 0.0
            rec = dict(idx=i, text=text, mp3=str(mp3), words=words,
                       speech_end=round(end, 3))
        doc.append(rec)
        print(f"{i:02d} {rec['speech_end']:5.2f}s {len(rec['words'])} words | {rec['text']}")
        print("   ", " ".join(f"{w['text']}@{w['t']:.2f}" for w in rec["words"]))
    (OUT / "tts3.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    print("total speech", round(sum(d["speech_end"] for d in doc), 2), "s")


if __name__ == "__main__":
    main()
