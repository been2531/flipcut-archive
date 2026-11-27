# 인천상륙작전 (Operation Chromite) — 58s English Short

`/workspace/downloads/incheon_landing_56s_final.mp4` — 1080x1920, 30fps, H.264 Main,
AAC 44.1 kHz stereo, `+faststart`, 58.02 s, 37 MB.

## Layout

| file | role |
|---|---|
| `mapdata.py` | Web-Mercator plate loading, geojson land masks, ocean shelf + bathymetric iso-lines, land grade (`natural` / `aster`) |
| `frame.py` | camera (`Shot`), plate warp (constant-border ocean), crimson / grey / cool-steel territory, scrim, vignette, grain |
| `typo.py` | Poppins-Bold with 4-5 px ink stroke, soft shadow, cached sprites, ink-tight bboxes |
| `art.py` | tapered tactical arrows, warships + wake, hero medallion, reticles, tide gauge, shockwave, orthographic globe |
| `scene.py` | the 12-scene storyboard, camera keys, territory front, subtitles |
| `audio.py` | edge-tts (`en-US-ChristopherNeural`) per scene + WordBoundary timings, drone/impacts/risers, 44.1 kHz mix |
| `render.py` | frames streamed to ffmpeg stdin (`rawvideo`), segment mode |
| `qa.py` | `globe_flip/core/quality_gate.py` sweep + WCAG contrast measurement |
| `assets/src/fetch_tiles.py` | NASA GIBS WMTS fetcher (Blue Marble Shaded Relief + Bathymetry, Landsat WELD, ASTER GDEM) |
| `assets/layers/` | baked plates: `*_style.png` (graded) + `*_masks.png` (R land, G DPRK, B ROK) |

## Rebuild

```bash
cd /workspace/work/incheon
python3 mapdata.py            # bake plates from assets/src
python3 audio.py              # voice + score -> out/mix.wav, out/voice.json
python3 qa.py                 # sample sweep -> out/qa.json
# memory-capped sandbox: render in scene-aligned segments, then concat
python3 render.py --out out/seg/s0.mp4 --start 0    --end 20.2
python3 render.py --out out/seg/s1.mp4 --start 20.2 --end 35.0
python3 render.py --out out/seg/s2.mp4 --start 35.0 --end 48.2
python3 render.py --out out/seg/s3.mp4 --start 48.2 --end 58.0
printf "file 's0.mp4'\nfile 's1.mp4'\nfile 's2.mp4'\nfile 's3.mp4'\n" > out/seg/list.txt
ffmpeg -f concat -safe 0 -i out/seg/list.txt -i out/mix.wav \
  -c:v copy -c:a aac -b:a 192k -ar 44100 -ac 2 -shortest -movflags +faststart out/final.mp4
```

Source imagery is public domain (NASA Blue Marble / Landsat WELD / ASTER GDEM, USGS·NASA·METI);
borders are Natural Earth-derived `korea_borders.geojson`.
