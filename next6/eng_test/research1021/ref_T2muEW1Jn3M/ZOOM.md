# Reference zoom level — "Why Broadway Splits Manhattan" (GeoGlobeTales, @GeoGlobeTales)
Source: https://www.youtube.com/shorts/T2muEW1Jn3M · 78 s · 3.9M views · uploaded 2026-07-25 · research only, never upload.
Only a 360×640 stream was available (format 18), so sharpness judgements are relative.
Files: `ref.mp4`, `contact_0p5s.jpg` (0.5 s), `key_a.jpg`, `key_b.jpg`, `closest.jpg`, `intro_10fps.jpg`.

## Closest zoom in the video
| time | ground width of frame (approx.) | imagery | how it's used |
|---|---|---|---|
| 0.0–0.6 s | ~0.8 km (row-house blocks readable) | photographic satellite/aerial (Google-Earth-like) | **moving only**: a fast pull-back fly-through behind a giant kinetic "Manhattan" title. It's never held, so motion hides softness |
| 0.6–1.5 s | 8 → ~25 km | satellite, darkened ~40 % except the island | Manhattan pops out as a pale lifted cut-out with a white bold label |
| 66–72 s (**closest held shot**) | **~2.5–3 km** (Midtown, about 8 avenues across) | satellite, darkened, **plus drawn white street-grid lines** on top | red neon Broadway line with glow; yellow open circles on each square; slow push and pan along the line |
| 73–78 s | ~4–5 km | same | photo callout cards (white frame + yellow label) pinned to squares |

Rest of the video sits at 10–30 km (whole island), or on the parchment "old map" style (14–64 s).

## What makes the close shot look premium even though the imagery isn't super sharp
1. The satellite is **darkened and desaturated**. The information is carried by a **vector overlay**: white street lines about 2–3 px at 1080w, a red neon route about 10 px core with 40 px glow, and yellow rings. The overlay is crisp, so the softness of the photo doesn't matter.
2. The camera is always moving (slow push/pan, about 3–6 %/s scale change), so there are no static frames.
3. Labels are white bold sans with a soft dark shadow. Photo inserts use a white 6 px frame and a yellow bold caption above.

## Recommended max zoom for Korea (shelters episode and later)
- **Held shots: ≥ 8–10 km frame width** on **Sentinel-2 L2A (10 m/px)**. At 1080 px wide, 10.8 km is about 1:1 with no upscaling, so it's sharp. Licence: Copernicus free/open data. Credit: "Contains modified Copernicus Sentinel data 2026". (Don't use EOX s2cloudless; it's CC BY-NC-SA.)
- **Closest shot allowed: ~2.5–3 km frame width** (neighbourhood/district, about the GGT Broadway level), **only with**:
  - satellite darkened 30–45 % and slightly blurred/denoised (Sentinel-2 is upscaled ~3.5×, so it's soft);
  - a crisp vector overlay on top: OSM roads as white 2–3 px lines (ODbL: "© OpenStreetMap contributors"), route in neon red/yellow, shelter pins as PNG props;
  - continuous camera motion (no static hold > 1.5 s).
- **Never closer than ~1 km held.** Sub-km (alley level) only as a ≤0.6 s motion-blurred fly-through, like GGT's 0.0 s intro, or with sharper licensed aerials (VWorld 국토교통부 aerial, needs a free API key; credit the source). That matches the user's "at most this much".
- NASA Blue Marble NG (500 m/px, public domain) only for ≥ 500 km frames (whole peninsula and wider). For 20–500 km, use Sentinel-2 (or Landsat 30 m for ≥ 30 km).
- Practical spec for the Seoul beat: start the peninsula at about 700 km wide, push to Seoul at about 40 km, then the district at about 3 km with the OSM street overlay + route + pins. Push in over ~2.5 s with ease-in-out and keep a slow drift.
