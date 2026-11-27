#!/usr/bin/env python3
"""edge-tts + word boundaries -> mp3 + words.json (exact caption timing)."""
import asyncio, json, sys, os
import edge_tts

TEXT = ("The pump clicks off before your tank is full. "
        "No sensor. No timer. A tiny hole near the tip pulls air the second the fuel covers it. "
        "That vacuum yanks a diaphragm, and the diaphragm drops the valve shut. "
        "No electronics. Just pressure.")

VOICE = "en-US-ChristopherNeural"
os.makedirs('demo', exist_ok=True)

async def main():
    com = edge_tts.Communicate(TEXT, VOICE, rate="+4%", boundary="WordBoundary")
    words, audio = [], bytearray()
    with open('demo/vo.mp3', 'wb') as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary") and chunk.get("text"):
                words.append(dict(w=chunk["text"],
                                  t=chunk["offset"] / 1e7,
                                  d=chunk["duration"] / 1e7))
    json.dump(dict(text=TEXT, voice=VOICE, words=words), open('demo/words.json', 'w'), indent=1)
    print(len(words), 'words; last end', round(words[-1]['t'] + words[-1]['d'], 2))

asyncio.run(main())
