#!/usr/bin/env python3
"""Step 1 of the Bible 5 Empires v2 film: Brian narration + WordBoundary timing.

Each of the 7 lines is synthesized on its own (en-US-BrianNeural, +0%) so the
cut can be placed on the line, and the service's WordBoundary events give the
word clock the kinetic subtitle follows. Writes out_bible_video/tts.json.

  python3 bible_tts.py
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

LINES = [
    "One city. Five empires. Fifteen hundred years.",
    "First came Pharaoh's army.",
    "The homeland split in two.",
    "Assyria wiped out the north.",
    "Babylon burned Jerusalem.",
    "Cyrus sent the exiles home.",
    "Then Rome took over.",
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
    doc = []
    for i, text in enumerate(LINES):
        mp3 = OUT / f"line{i + 1:02d}.mp3"
        words = asyncio.run(synth(text, mp3))
        end = max((w["t"] + w["d"]) for w in words) if words else 0.0
        rec = dict(idx=i + 1, text=text, mp3=str(mp3), words=words,
                   speech_end=round(end, 3))
        doc.append(rec)
        print(f"{i + 1:02d} {end:5.2f}s {len(words)} words | {text}")
        print("   ", " ".join(f"{w['text']}@{w['t']:.2f}" for w in words))
    (OUT / "tts.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    print("total speech", round(sum(d["speech_end"] for d in doc), 2), "s")


if __name__ == "__main__":
    main()
