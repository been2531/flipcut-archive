# B1v3: Korea 110V→220V, satellite map-zoom remake (proof of the mapr3 renderer)

- **Output:** b1v3.mp4. 1080×1920, 30 fps, 34.57 s, H.264 CRF15 with AAC 192k.
- **Status:** NOT queued. No READY_v2 file; do not create one without user approval.
- **Comparison sheet:** compare_B1v3_vs_Tibet.jpg (top row of each pair is B1v3, bottom row is the Tibet reference yCNSI_EUDow, at the same timestamps).
- **Motion:** motion_b1v3.json, computed by motion_b1v3.py with the same metric as research1021/motion.py, after a 360p / 450 kbps re-encode.

## Measurements
| | still_frac | longest still | events (diff>10) | s/event | mean motion |
|---|---|---|---|---|---|
| **B1v3** | **0.5%** | 0.17 s | 22 | 1.6 | 9.57 |
| B1 (old) | 30.1% | 1.67 s | 17 | 2.0 | 6.97 |
| Tibet reference | 2.2% | 0.83 s | 51 / 60 s | 1.2 | 11.21 |

- **Loudness** (ffmpeg ebur128 on the final mp4): **−17.0 LUFS integrated, true peak −2.6 dBTP**.
- **Audio bed:** continuous BGM (−18 dB relative to voice, −3 dB ducking), with no gaps. 70+ synthesized SFX (whoosh, zoom, pop, tick, thud, stamp, zap, bell, sparkle); the list is in sfx_events.json.

## Renderer (mapr3.py)
Deviation from the task: this is Python skia/numpy, not Remotion/three.js. three.js isn't installed, and the proven B1 stack is skia.
- **Base:**
  - Sentinel-2 cloudless 2016 plus Terrain-Tiles hillshade, with Blue Marble bathymetry ocean.
  - Three web-mercator mosaics in ../../maps3: world z4, East Asia z6, Korea z9 (lon 121.5–134.5, lat 29.5–42.5).
  - The mosaics cross-fade by zoom with trilinear mipmaps.
  - An orthographic globe opens and closes the loop.
- **Overlays and effects:**
  - Labels on the terrain, anchored to geo coordinates.
  - Glowing draw-on borders.
  - Flag fills clipped to the territory: KR, US and JP; flags are Wikimedia public-domain SVGs.
  - Animated bolt icons along paths (Japan→US arc, Samcheok→nationwide route), wire pulses, counters, rings and pins.
  - Procedural parallax clouds during fly-throughs.
  - Motion blur by sub-frame accumulation (up to 8 samples) on fast moves, camera shake, sepia for the 1970s, vignette.
- **Text:** captions are drawn in the frame. Each is a small single white line of ≤5 words at 67.5% height, max width 78%; nothing in the top 12%.
- **Loop:** the last 1.3 s flies back to the frame-0 globe. The badge sits top-left in the last scene. The seam differs only by the badge and caption.
- **Narration:** the existing B1 narration is reused (b1loop/voice.wav with atempo 1.058). The opening line stays "This country rewired 17 million homes", because the loop line "If it's round, that's because…" feeds it. No new TTS was run.

## Description credits (add to the episode description)
- Satellite imagery: Sentinel-2 cloudless (https://s2maps.eu) by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017), CC BY 4.0.
- Terrain: Terrain Tiles on AWS (Mapzen): SRTM, GMTED2010, ETOPO1.
- Ocean and globe: NASA Visible Earth, Blue Marble.
- Borders: Natural Earth (public domain).
- Flags: Wikimedia Commons (public domain).
- Music: "Sneaky Spelunking", Joel Cummins (YouTube Audio Library).
- Facts: KEPCO (1973–2005, 17.53M households, 2× power, 75% less loss); US DOC "Electric Current Abroad" (2002); US DOE. The source list is in b1/meta.json.

## Rebuild
```
/workspace/venv-map/bin/python b1v3.py still 9.8 /tmp/x_%.jpg          # preview frames
cat jobs.txt | xargs -P 8 -L 1 sh -c '/workspace/venv-map/bin/python b1v3.py $0 $1 $2'   # ~3.5 min on 8 cores
ffmpeg -f concat -safe 0 -i concat.txt -c copy video.mp4
python3 mix3.py 5.8                                                     # → mix.wav (−17 LUFS)
ffmpeg -i video.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest b1v3.mp4
```
